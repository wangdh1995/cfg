#
#                             ==(W{==========-      /===-
#                               ||  (.--.)         /===-_---~~~~~~~~~------____
#                               | \_,|**|,__      |===-~___                _,-'
#                  -==\\        `\ ' `--'   ),    `//~\\   ~~~~`---.___.-~~
#              ______-==|        /`\_. .__/\ \    | |  \\           _-~`
#        __--~~~  ,-/-==\\      (   | .  |~~~~|   | |   `\        ,'
#     _-~       /'    |  \\     )__/==0==-\<>/   / /      \      /
#   .'        /       |   \\      /~\___/~~\/  /' /        \   /'
#  /  ____  /         |    \`\.__/-~~   \  |_/'  /          \/'
# /-'~    ~~~~~---__  |     ~-/~         ( )   /'        _--~`
#                   \_|      /        _) | ;  ),   __--~~
#                     '~~--_/      _-~/- |/ \   '-~ \
#                    {\__--_/}    / \\_>-|)<__\      \
#                    /'   (_/  _-~  | |__>--<__|      |
#                   |   _/) )-~     | |__>--<__|      |
#                   / /~ ,_/       / /__>---<__/      |
#                  o-o _//        /-~_>---<__-~      /
#                  (^(~          /~_>---<__-      _-~
#                 ,/|           /__>--<__/     _-~
#              ,//('(          |__>--<__|     /                  .----_
#             ( ( '))          |__>--<__|    |                 /' _---_~\
#          `-)) )) (           |__>--<__|    |               /'  /     ~\`\
#         ,/,'//( (             \__>--<__\    \            /'  //        ||
#       ,( ( ((, ))              ~-__>--<_~-_  ~--____---~' _/'/        /'
#     `~/  )` ) ,/|                 ~-_~>--<_/-__       __-~ _/
#   ._-~//( )/ )) `                    ~~-'_/_/ /~~~~~~~__--~
#    ;'( ')/ ,)(                              ~~~~~~~~~~
#   ' ') '( (/
#     '   '  `
import glob
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple, Union)

from quixote.core import QNode, qlog
from x3 import x3, x3_group

from tools import xmlelempuller, xmlpuller


class IcdExpert(QNode):
    """
    Docstring example
    """

    def __init__(self, icdDir: str):
        super().__init__()

        self.const.icdfolder: str = icdDir  # "Files/Model System Elements"

        self.const.xmllist: List[str] = glob.glob(
            "{}/**/*.xml".format(self.const.icdfolder), recursive=True)

        self.var.xmltype_fpathlist_map: Dict[str, List[str]] = self._xmltype_fpathlist_map(
            self.const.xmllist)

        self.var.lblist: x3_group = self._lblist(
            self.var.xmltype_fpathlist_map.get("CCR",[]) + self.var.xmltype_fpathlist_map.get("LogicalBuses",[]))

        self.qout.hwlbportlist: List[Tuple[str, str]] = self.var.lblist.map(
            lambda x: tuple(x.selectall("Port_Ref").map(lambda y: y.attrib("Name"))))

        self.qout.switchlist: List[str] = self._switchlist(
            self.var.xmltype_fpathlist_map.get("CCR",[]))

        self.qout.hwlist: List[str] = self._hardwarelist(
            self.var.xmltype_fpathlist_map)

        self.qout.hwinfo: Dict[str, Union[List[Tuple[str, str]], Dict[str,
                                                                      List[Tuple[str, str]]]]] = self._hardwareinfo(self.var.xmltype_fpathlist_map)

        self.qout.rdiulist: List[str] = [
            hw for hw in self.qout.hwlist if hw.startswith('RDIU')]

        # [(APP_NAME, ROOT_TAG, FILE_PATH, APP_CLASS_NAME, CLASS_ROOT_TAG, CLASS_FILE_PATH)]
        self.qout.app_type_class_fpathlist: List[Tuple[str, str, str, str, str, str]] = self._app_type_class_fpathlist(
            self.var.xmltype_fpathlist_map.get("SwitchApplication",[]) +
            self.var.xmltype_fpathlist_map.get("A653ApplicationComponent",[]) +
            self.var.xmltype_fpathlist_map.get("RIUApplication",[]) +
            self.var.xmltype_fpathlist_map.get("HostedFunction",[]) +
            self.var.xmltype_fpathlist_map.get("EmbFcn",[]),
            self.var.xmltype_fpathlist_map.get("SwitchApplicationClass",[] )+
            self.var.xmltype_fpathlist_map.get("A653ApplicationComponentClass",[]) +
            self.var.xmltype_fpathlist_map.get("RIUApplicationClass",[]) +
            self.var.xmltype_fpathlist_map.get("HostedFunctionClass",[]) )

        self.const.riu_hw_list:Set[str] = self._riuhw_list(self.var.xmltype_fpathlist_map.get("RIU",[]))
        self.qout.rdiu_ipaddresslist: List[Tuple[str, str]] = self._rdiu_ipaddresslist(
                self.var.xmltype_fpathlist_map.get("RIUApplication",[]) +   self.var.xmltype_fpathlist_map.get("HostedFunction",[]))

        self.qout.applist: List[str] = [app for app,
                                        *_ in self.qout.app_type_class_fpathlist]

    def update(self) -> bool:
        return True

    def _riuhw_list(self,riu_path_list: List[str]):
        riu_list = [xmlpuller.get(fpath).getroot()
                        for fpath in riu_path_list]
        return set([riu.attrib["Name"] for riu in riu_list])

    def _xmltype_fpathlist_map(self, xmllist: List[str]) -> Dict[str, List[str]]:
        """Catagory files by type
        """
        iter_ = iter((xmlpuller.get(fpath).getroot().tag, fpath)
                     for fpath in xmllist)
        xmltype_fpathlist_map: Dict[str, List[str]] = {}
        for tag, fpath in iter_:
            if tag not in xmltype_fpathlist_map:
                xmltype_fpathlist_map[tag] = []
            xmltype_fpathlist_map[tag].append(fpath)
        #!for
        return xmltype_fpathlist_map

    def _switchlist(self, ccr_fpathlist: List[str]) -> List[str]:
        all_acs_names: Set[str] = set()
        for ccr_root in iter(xmlpuller.get(fpath).getroot() for fpath in ccr_fpathlist):
            acs_name_list = x3(ccr_root).selectall(
                ".//ACS").map(lambda x: x.attrib('Name'))
            all_acs_names.update(set(acs_name_list))
        #!for
        return sorted(list(all_acs_names))

    def _lblist(self, lb_fpathlist: List[str]) -> x3_group:
        lblist: List[x3] = []
        for root in iter(xmlpuller.get(fpath).getroot() for fpath in lb_fpathlist):
            lblist.extend(x3(root).selectall(".//LB").toarray())
        return x3_group(lblist)

    def _hwlinkage(self, switchlist: List[str], lblist: x3_group) -> Tuple[List[str], List[str]]:
        """[Deprecate]Hardware connected with switch is a664 hardware
        Args:
            switchlist: Switches' names defined in ICD
            lblist: Logic Bues xml elements 
        Returns:
            (a664_hardwares, peripheral_hardwares)
        """
        def lb_hardwareset(lb: x3) -> Set[str]:
            lb_hw_list: List[str] = lb.selectall("Port_Ref").map(
                lambda x: x.attrib("Name").split('.')[-2])
            return set(lb_hw_list)

        lb_hwset_list: List[Set[str]] = lblist.map(lb_hardwareset)
        sw_hwset: Set[str] = set(switchlist)

        a664_hwset: Set[str] = set()
        peripheral_hw: Set[str] = set()

        for lb_hwset in lb_hwset_list:
            if len(sw_hwset & lb_hwset) > 0:
                a664_hwset |= lb_hwset - sw_hwset
            else:
                peripheral_hw |= lb_hwset

        peripheral_hw -= a664_hwset
        return (sorted(list(a664_hwset)), sorted(list(peripheral_hw)))

    def _hardwarelist(self, xmltype_fpathlist_map: Dict[str, List[str]]):
        hw_fpath_map: Dict[str, List[str]] = {}
        for roottag, fpathlist in xmltype_fpathlist_map.items():
            for fpath in fpathlist:
                if 'Hardware' not in fpath or 'Instances' not in fpath:
                    continue
                if roottag not in hw_fpath_map:
                    hw_fpath_map[roottag] = []
                hw_fpath_map[roottag].append(fpath)

        hwlist = []
        for roottag, fpathlist in hw_fpath_map.items():
            for fpath in fpathlist:
                hwlist.append(xmlpuller.get(fpath).getroot().attrib["Name"])
        #!for
        return hwlist

    def _hardwareinfo(self, xmltype_fpathlist_map: Dict[str, List[str]]) -> Dict[str, Union[List[Tuple[str, str]], Dict[str, List[Tuple[str, str]]]]]:

        lruhw_fpath_list: List[Tuple[str, str]] = [(xmlpuller.get(fpath).getroot(
        ).attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("LRU",[])]
        lruhwclass_fpath_list: List[Tuple[str, str]] = [(xmlpuller.get(fpath).getroot(
        ).attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("LRUClass",[])]

        riuhw_fpath_list: List[Tuple[str, str]] = [(xmlpuller.get(fpath).getroot(
        ).attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("RIU",[])]
        riuhwclass_fpath_list: List[Tuple[str, str]] = [(xmlpuller.get(fpath).getroot(
        ).attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("RIUClass",[])]

        arshw_fpath_list: List[Tuple[str, str]] = [(xmlpuller.get(fpath).getroot(
        ).attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("ARS",[])]
        arshwclass_fpath_list: List[Tuple[str, str]] =  [(xmlpuller.get(fpath).getroot(
        ).attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("ARSClass",[])]

        ccrhwclass_fpath_info: Dict[str, List[Tuple[str, str]]] = {
            "CCR": [(xmlpuller.get(fpath).getroot().attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("CCR",[])],
            "ACSClass": [(xmlpuller.get(fpath).getroot().attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("ACSClass",[])],
            "GPMClass": [(xmlpuller.get(fpath).getroot().attrib["Name"], fpath) for fpath in xmltype_fpathlist_map.get("GPMClass",[])]
        }

        hwinfo: Dict[str, Union[List[Tuple[str, str]], Dict[str, List[Tuple[str, str]]]]] = {
            "LRU": lruhw_fpath_list,
            "LRUClass": lruhwclass_fpath_list,
            "RIU": riuhw_fpath_list,
            "RIUClass": riuhwclass_fpath_list,
            "ARS": arshw_fpath_list,
            "ARSClass": arshwclass_fpath_list,
            "CCR_Info": ccrhwclass_fpath_info
        }
        return hwinfo

    def _rdiu_ipaddresslist(self, rdiuapp_fpathlist: List[str]) -> List[Tuple[str, str]]:
        """
        Returns:
            [RDIU_HW_NAME, IPADDRESS]
        """
        # app_rootlist = [xmlpuller.get(fpath).getroot()
        #                 for fpath in rdiuapp_fpathlist]
        # hw_ip_list = [(root.get("Hardware",""), root.get("IpAddress","")) for root in app_rootlist]
        hw_ip_list = [(riu, "-1") for riu in self.const.riu_hw_list]
        return list(filter(lambda x:x[0] in self.const.riu_hw_list,hw_ip_list))


    def _app_type_class_fpathlist(self, app_fpathlist: List[str], appclass_fpathlist: List[str]) -> List[Tuple[str, str, str, str, str, str]]:
        """
        Returns:
            [(APP_NAME, ROOT_TAG, FILE_PATH, APP_CLASS_NAME, CLASS_ROOT_TAG, CLASS_FILE_PATH)]
        """
        app_rootlist = [xmlpuller.get(fpath).getroot()
                        for fpath in app_fpathlist]
        iter_app_roottag = iter(root.tag for root in app_rootlist)
        iter_app_name = iter(root.attrib["Name"] for root in app_rootlist)

        app_class_rootlist = [xmlpuller.get(
            fpath).getroot() for fpath in appclass_fpathlist]
        iter_app_class_name = iter(
            root.attrib["Name"] for root in app_class_rootlist)
        iter_app_class_roottag = iter(root.tag for root in app_class_rootlist)

        app_class_type_fpathlist = list(
            zip(iter_app_class_name, iter_app_class_roottag, appclass_fpathlist))
        app_type_fpathlist = list(
            zip(iter_app_name, iter_app_roottag, app_fpathlist))

        app_class_type_fpath_map: Dict[str, Tuple[str, str]] = dict(
            (name, (roottag, fpath))for name, roottag, fpath in app_class_type_fpathlist)

        app_type_class_fpathlist: List[Tuple[str,
                                             str, str, str, str, str]] = []
        for i, root in enumerate(app_rootlist):
            app_type_fpath: Tuple[str, str, str] = app_type_fpathlist[i]
            if root.get("NameDef") is None:
                app_type_class_fpathlist.append(app_type_fpath + ("", "", ""))
                continue
            appclass_type_fpath: Tuple[str, str, str] = (
                root.attrib["NameDef"],) + app_class_type_fpath_map[root.attrib["NameDef"]]  # type: ignore
            app_type_class_fpathlist.append(
                app_type_fpath + appclass_type_fpath)  # type: ignore
        #!for
        return app_type_class_fpathlist
