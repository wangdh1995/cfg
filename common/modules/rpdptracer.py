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
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple, Union,
                    Optional, Set, Tuple)

from quixote.core import QNode, qlog
from x3 import x3, x3_group
from RGW_ import IcdReader
from ..operation import fold_tuplelist, recursive_parent


# ==========================================
#   RgwRPDPTracer
# ==========================================
class RgwRPDPTracer(QNode):
    """Trace back RGW ports in ICD ports
    # --- Prerequisites
    # ---------------------------------------------------------------------------------------------------------------------------
    # [ ** RGW FILE ** ]                                           | [** Destination XML element structure ** ]
    # ---------------------------------------------------------------------------------------------------------------------------
    # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
    #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
    #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
    #           <DP>[+]                         <DP>[+]            |
    #  ---------------------------------------------------------------------------------------------------------------------------
    #  [ ** RGW FILE ** ]                                        | MESSAGE DESTINATION ICD FILE [APP_GPM.xml]
    #  ---------------------------------------------------------------------------------------------------------------------------
    # <HFSamplingPort | HFQueuingPort>                           |  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
    #   <A664Message>[1]                            |---------------> <RP>[+]
    #     <DS>[+]                                   |            |      <Pub_Ref>[1]
    #       <A429Word | RS422Word>[1]               |
    #         <DP>[+]                               |
    #           <GW_Pub_Ref>[*]  -------------------|
    #         </DP>                                               ----------------------------------------------------------------
    #         <GW_Pub_Ref>[*]                                     | MESSAGE SOURCE ICD FILE [HF_FCM1.xml]
    #         <Copy_Ref>[1]    <--------------------|             ----------------------------------------------------------------
    #         ------                                |               <A429Port>
    #     <DS Name="FSSX">[+]                       |                 <A429Channel>[1]
    #                                               |-----------------  <A429Word>[+]
    #                                                                     <DP>[+]
    """
    def __init__(self, icdreader: IcdReader):
        super().__init__()
        self.icdreader: IcdReader = icdreader
        self.qin.app_fpathlist = [(icdreader.get(fpath).getroot().attrib["Name"], fpath)
                                  for fpath in (icdreader.xmltype_fpathlist_dict['SwitchApplication'] +
                                                icdreader.xmltype_fpathlist_dict['RIUApplication'] +
                                                icdreader.xmltype_fpathlist_dict['A653ApplicationComponent'] +
                                                icdreader.xmltype_fpathlist_dict['HostedFunction'] +
                                                icdreader.xmltype_fpathlist_dict['RemoteGateway']
                                                )]

        self.qin.rgw_app_fpathlist = [(icdreader.get(fpath).getroot().attrib["Name"], fpath) for fpath in
                                      icdreader.xmltype_fpathlist_dict['RemoteGateway']]

        # Output DP's port and RP's port pairing table
        self.qout.dport_rport_table: Dict[x3, List[x3]] = {}

    def update(self) -> bool:
        app_fpathmap: Dict[str, str] = dict((app, fpath) for app, fpath in self.qin.app_fpathlist)
        rgw_fpathlist: List[str] = [fpath for app, fpath in self.qin.rgw_app_fpathlist]
        dport_rport_table: Dict[x3, List[x3]] = self._rgw_dport_rport_map(rgw_fpathlist, app_fpathmap=app_fpathmap)
        self.qout.dport_rport_table = dport_rport_table
        return True

    def _rgw_dport_rport_map(self, rgw_fpathlist: List[str], *, app_fpathmap: Dict[str, str]) -> Dict[x3, List[x3]]:

        support_porttags = frozenset(['HFQueuingPort', 'HFSamplingPort', 'A653SamplingPort', 'A653QueuingPort',
                                      'A429Port', 'RS422Port', 'CANPort', 'AnalogPort'])
        a664type = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])

        lower_to_a664_rgw: List[str] = [fpath for fpath in rgw_fpathlist if
                                        "_A664_" not in self.icdreader.get(fpath).getroot().attrib["Name"]]
        a664_to_lower_rgw: List[str] = [fpath for fpath in rgw_fpathlist if
                                        "_A664_" in self.icdreader.get(fpath).getroot().attrib["Name"]]

        # LOWER TO A664
        all_gw_pub_ref_group: x3_group = x3_group([])
        for fpath in sorted(lower_to_a664_rgw):
            rgw_root = self.icdreader.get(fpath).getroot()
            gw_pub_ref_group = x3(rgw_root).selectall(".//Gw_Pub_Ref")
            all_gw_pub_ref_group._group.extend(gw_pub_ref_group._group)
        # !for
        rgw_dport_rport_table: Dict[x3, Union[Set[x3], List[x3]]] = {}
        for gw_pub_ref in all_gw_pub_ref_group:
            dport: Optional[x3] = recursive_parent(gw_pub_ref, tags=support_porttags)
            if dport is None or dport.tag not in a664type:
                continue
            dst_app_name: str = gw_pub_ref.attrib("DestName").split(".")[0]
            if dst_app_name not in app_fpathmap:
                print("Gw_Pub_Ref NOT Exist: " + gw_pub_ref.attrib("DestGuid"))
                continue
            rp_elem = self.icdreader.getelem(app_fpathmap[dst_app_name], gw_pub_ref.attrib("DestGuid"))
            if rp_elem is None:
                print("RP NOT Exist: " + gw_pub_ref.attrib("DestGuid"))
                continue
            rport: Optional[x3] = recursive_parent(x3(rp_elem), tags=support_porttags)
            if rport is None or rport.tag not in a664type:
                continue
            if dport not in rgw_dport_rport_table:
                rgw_dport_rport_table[dport] = set()
            rgw_dport_rport_table[dport].add(rport)
        # !for

        # A664 TO LOWER
        all_dataflow_ref_group: x3_group = x3_group([])
        for fpath in sorted(a664_to_lower_rgw):
            rgw_root = self.icdreader.get(fpath).getroot()
            dataflow_ref_group: x3_group = x3(rgw_root).selectall(".//Dataflow_Ref")
            all_dataflow_ref_group._group.extend(dataflow_ref_group._group)
        # !for
        for dataflow_ref in all_dataflow_ref_group:
            rport: Optional[x3] = recursive_parent(dataflow_ref, tags=support_porttags)  # type: ignore
            if rport is None or rport.tag not in a664type:
                continue
            src_app_name: str = dataflow_ref.attrib("SrcName").split(".")[0]
            if src_app_name not in app_fpathmap:
                print("Name of Dataflow_Ref NOT Exist: " + src_app_name + " " + dataflow_ref.attrib("SrcGuid"))
                continue
            dport: x3 = x3(
                self.icdreader.getelem(app_fpathmap[src_app_name], dataflow_ref.attrib("SrcGuid")))  # type: ignore
            if dport._elem is None:
                print(src_app_name + " Exist BUT Dataflow_Ref NOT Exist: " + dataflow_ref.attrib("SrcGuid"))
                continue
            if dport not in rgw_dport_rport_table:
                rgw_dport_rport_table[dport] = set()
            rgw_dport_rport_table[dport].add(rport)
        # !for
        return dict( (dport, list(rport_set)) for dport, rport_set in rgw_dport_rport_table.items() )


# ==========================================
#   RPDPTracer
# ==========================================
class RPDPTracer(QNode):
    """Trace back RP/Pub_Ref to sending point DP or parent data structure
    # --- Prerequisites
    # ---------------------------------------------------------------------------------------------------------------
    #  HF_BEIDOU.xml                    |                  HF_IDU1.xml | HF_IDU2.xml | HF_IDU3.xml ...
    # ---------------------------------------------------------------------------------------------------------------
    #  <RS422Port>                                         <HFQueuingPort>
    #     <RS422Message>                                     <RP>
    #         <RS422Word>               ------------------     <Pub_Ref>
    #              <DP>     <-----------|                    </>
    #         </>                                            <RP>
    #     </>                            ------------------    <Pub_Ref>
    #   </>                              |                   </>
    #  <RS422Port>                       |                 </>
    #     <RS422Message>                 |   
    #         <RS422Word>                |
    #             <DP>     <-------------|
    #         </>
    #     </>
    #   </>
    """
    A429DP_TO_A664RP     = 1
    RS422DP_TO_A664RP    = 2
    A825DP_TO_A664RP     = 3
    ANALOGDP_TO_A664RP   = 4
    A664DP_TO_LOWSPEEDRP = 5
    A664DP_TO_A664RP     = 6

    def __init__(self, icdreader: IcdReader):
        super().__init__()

        self.icdreader: IcdReader = icdreader

        # [app fpath]
        self.qin.app_fpathlist = [(icdreader.get(fpath).getroot().attrib["Name"], fpath) 
            for fpath in (icdreader.xmltype_fpathlist_dict['SwitchApplication'] +
            icdreader.xmltype_fpathlist_dict['RIUApplication'] + 
            icdreader.xmltype_fpathlist_dict['A653ApplicationComponent'] + 
            icdreader.xmltype_fpathlist_dict['HostedFunction']
            )]

        # Output DP's element and RP's element table
        self.qout.dpe_rp_table: Dict[x3, List[x3]] = {}
        # Output DP's port and RP's port pairing table
        self.qout.dport_rport_table: Dict[x3, List[x3]] = {}

        self.var.protocal = self.A429DP_TO_A664RP

    @property
    def protocal(self):
        return self.var.protocal

    @protocal.setter
    def protocal(self, val):
        self.var.protocal = val

    def update(self) -> bool:
        app_fpathmap: Dict[str, str] = dict((app, fpath) for app, fpath in self.qin.app_fpathlist)
        rp_app_fpathlist: List[str] = [fpath for app, fpath in self.qin.app_fpathlist]
        
        self.qout.dpe_rp_table = self._dp_rplist_map(rp_app_fpathlist, 
            app_fpathmap=app_fpathmap, 
            dp_porttype=self.var.protocal)
        
        dport_rport_table: Dict[x3, List[x3]] = self._dport_rportlist_map(self.qout.dpe_rp_table)
        self.qout.dport_rport_table = dport_rport_table
        return True

    def _dp_rplist_map(self, rp_app_fpathlist: List[str], 
                       *, 
                       app_fpathmap: Dict[str, str], 
                       dp_porttype: int) -> Dict[x3, List[x3]]:
        """find DP and RP list corresponding pairs
        extract (A653SamplingPort|HFSamplingPort|A653QueuingPort|HFQueuingPort)/RP/Pub_Ref information.
        Get "SrcName" first word to get application name(file name) and look for the SrcGuid to find <_Element>.
        There are two categories of source element (A429Word|DP). If <A429Word> is the source so this <RP> is made of whole word,
        if <DP> is the source so this <RP> is made of one <DP> in its <A429Word>.
        
        A429Port                                   A653SamplingPort|HFSamplingPort|A653QueuingPort|HFQueuingPort
        |- A429Channel                             |- RP
            |- A429Word   ------------------>         |- Pub_Ref
        ...                                        ...
            |- A429Word                             |- RP
                |- DP     ------------------>         |- Pub_Ref

        <RS422> is similar
        RS422Port                                   A653SamplingPort|HFSamplingPort|A653QueuingPort|HFQueuingPort
        |- RS422Message                             |- RP
            |- RS422Word    ------------------>        |- Pub_Ref
        ...                                        ...
            |- RS422Word                            |- RP
               |- DP        ------------------>        |- Pub_Ref
        """

        rp_app_rootlist = [self.icdreader.get(fpath).getroot() for fpath in rp_app_fpathlist]
        rp_pubref_grouplist = [x3(rp_app_root).selectall(".//RP/Pub_Ref") for rp_app_root in rp_app_rootlist]

        def find_dp(rp_pubref: x3) -> Tuple[x3, x3]:
            src_app = rp_pubref.attrib("SrcName")[:rp_pubref.attrib("SrcName").find('.')]
            if src_app not in app_fpathmap:
                print("Name of Pub_Ref NOT Exist: " + src_app + " " + rp_pubref.attrib("SrcGuid"))
                return None
            src_app_fpath = app_fpathmap[src_app]
            # src_elem can be DP | Word | DS | Message..
            src_elem = self.icdreader.getelem(src_app_fpath, rp_pubref.attrib("SrcGuid"))
            if src_elem is None:
                print("Pub_Ref NOT Exist: " + rp_pubref.attrib("SrcGuid"))
                return None
            return (x3(src_elem), rp_pubref.parent())

        all_dpe_rp_list: List[Tuple[x3, x3]] = []
        for rp_pubref_group in rp_pubref_grouplist:
            # [(DP|Word|DS|Message.., RP)]
            dpe_rp_list: List[Tuple[x3, x3]] = rp_pubref_group.map(find_dp)
            dpe_rp_list = filter(lambda x:x,dpe_rp_list)
            all_dpe_rp_list.extend(dpe_rp_list)

        # here goes filter part
        if dp_porttype == RPDPTracer.A429DP_TO_A664RP:
            dporttype = frozenset(["A429Port"])
            rporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.RS422DP_TO_A664RP:
            dporttype = frozenset(["RS422Port"])
            rporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.A825DP_TO_A664RP:
            dporttype = frozenset(["CANPort"])
            rporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.ANALOGDP_TO_A664RP:
            dporttype = frozenset(["AnalogPort"])
            rporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.A664DP_TO_LOWSPEEDRP:
            dporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
            rporttype = frozenset(["A429Port", "RS422Port", "HFSamCANPortplingPort", "AnalogPort"])
        elif dp_porttype == RPDPTracer.A664DP_TO_A664RP:
            dporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
            rporttype = frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        support_porttags = frozenset(['HFQueuingPort', 'HFSamplingPort', 'A653SamplingPort', 'A653QueuingPort',
                    'A429Port', 'RS422Port', 'CANPort', 'AnalogPort'])

        filtered_dp_rplist: List[Tuple[x3, x3]] = []
        for dpe, rpe in all_dpe_rp_list:
            dport = recursive_parent(dpe, tags=support_porttags)
            if dport and dport.tag not in dporttype:
                continue
            rport = recursive_parent(rpe, tags=support_porttags)
            if rport and rport.tag not in rporttype:
                continue
            filtered_dp_rplist.append((dpe, rpe))
        #!for
        return fold_tuplelist(filtered_dp_rplist)

    def _dport_rportlist_map(self, dpe_rp_table: Dict[x3, List[x3]]) -> Dict[x3, List[x3]]:
        porttags = frozenset(['HFQueuingPort', 'HFSamplingPort', 
                    'A429Port', 'RS422Port', 
                    'A653SamplingPort', 'A653QueuingPort',
                    'CANPort', 'AnalogPort'])

        dport_rport_table: Union[Dict[x3, Set[x3]], Dict[x3, List[x3]]] = {}
        for dpe, rplist in dpe_rp_table.items():
            dport: Optional[x3] = recursive_parent(dpe, tags=porttags)
            if not dport:
                continue
            rport_set: Set[x3] = set(recursive_parent(rp, tags=porttags) for rp in rplist)
            if dport not in dport_rport_table:
                dport_rport_table[dport] = rport_set - {None} #BUG: (here is the bug)
            else:
                dport_rport_table[dport].update(rport_set - {None})
        #!for
        return dict( (dport, list(rport_set)) for dport, rport_set in dport_rport_table.items() )
