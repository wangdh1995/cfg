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
                    Optional, Set, Tuple)

import networkx as nx
from networkx import DiGraph
from quixote.core import QNode, qlog
from x3 import x3, x3_group

import common
from common.icdfiles import NetworkTopo
from common.ngraph import NetworkGraph
from tools import fold_tuplelist, xmlelempuller, xmlpuller


class RgwRPDPSorter(QNode):
    def __init__(self, nettopo: NetworkTopo):
        super().__init__()

        self.qin.rdiulist: List[str] = []
        self.qin.hwlbportlist: List[Tuple[str]] = []

        # {rdiu, rdiu_linkedhardwares}
        self.var.rdiulinked_hwportset_map: Dict[str, Set[str]] = {}
        # {hardware, linked_rdius}
        self.var.inverse_rdiulinked_hwportset_map: Dict[str, Set[str]] = {}
        # all DP RP in whole network
        self.qin.linked_dport_rport_table: Dict[x3, List[x3]] = {}
        # DP RP through one RGW
        self.qout.rgw_linked_dport_rport_table: Dict[str, Dict[x3, List[x3]]] = {}
        self.qin.dpe_rp_table: Dict[x3, List[x3]]  = {}
        self.qout.rgw_dpe_rp_table : Dict[str, Dict[x3, List[x3]]] = {}
        # emb_rp_dp_table->Dict[emb_ref,Dict[rp,list[dpe]]]
        self.qin.emb_rp_dp_table: Dict[str, List[ Dict[ x3,List[x3] ]]] = {}
    
        # inverse of `linked_dport_rport_table`
        # self.qout.linked_rport_dport_table: Dict[x3, List[x3]] = {}

        self._nettopo = nettopo

    def update(self) -> bool:
        self.qout.rgw_linked_dport_rport_table = self.rgw_linked_dport_rport_table(
            self.qin.rdiulist,
            self.qin.linked_dport_rport_table)

        self.qout.rgw_dpe_rp_table = self.rgw_dpe_rp_table(
            self.qin.rdiulist,
            self.qin.dpe_rp_table)
        return True

    def rgw_dpe_rp_table(self,rdiulist: List[str],dpe_rp_table: Dict[x3, List[x3]] )-> Dict[str, Dict[x3, List[x3]]]:
        """
        """
        rgw_dpe_rp_map: Dict[str, List[Tuple[x3, x3]]] = dict(
            (rdiu, []) for rdiu in rdiulist)

        for dpe, rplist in dpe_rp_table.items():
            dport = self._port_parent(dpe)
            if dport is None :
                continue
            dpphysical = dport.attrib("Physical")
            rrdiu_list = []
            drdiu_list = []
            if(dpphysical is not None):
                dport_hw: str = dport.getroot().attrib("Hardware")
                dp_phys_port = dpphysical.split(".")[1]
                srchw_list: List[str] = self._nettopo.out_hws(dport_hw)
                drdiu_list = [srchw for srchw in srchw_list if self._nettopo.linkage(
                    dport_hw, srchw)["SrcPort"].find(dp_phys_port) > -1]
            for rp in rplist:
                rport = self._port_parent(rp)
                if rport is None :
                    continue
             
                rpphysical = rport.attrib("Physical")
                if rpphysical is not None:
                    rp_hw: str = rport.getroot().attrib("Hardware")
                    rp_phys_port = rpphysical.split(".")[1]
                    srchw_list: List[str] = self._nettopo.in_hws(rp_hw)
                    rrdiu_list = [srchw for srchw in srchw_list if self._nettopo.linkage(
                        srchw, rp_hw)["DstPort"].find(rp_phys_port) > -1]

                for rdiu in (set(rrdiu_list) | set(drdiu_list)):
                    if rdiu not in rgw_dpe_rp_map:
                        rgw_dpe_rp_map[rdiu] = []
                    rgw_dpe_rp_map[rdiu].append(
                        (dpe, rp))

        rgw_dpe_rp_table: Dict[str, Dict[x3, List[x3]]] = dict(
            (rdiu, dict()) for rdiu in rdiulist)
        for rdiu, dp_rp_list in rgw_dpe_rp_map.items():
            rgw_dpe_rp_table[rdiu] = fold_tuplelist(dp_rp_list)

        return rgw_dpe_rp_table




    def rgw_linked_dport_rport_table(self,
                                     rdiulist: List[str],
                                     linked_dport_rport_table: Dict[x3, List[x3]]) -> Dict[str, Dict[x3, List[x3]]]:
        """
        """
        rgw_linked_dport_rport_list_map: Dict[str, List[Tuple[x3, x3]]] = dict(
            (rdiu, []) for rdiu in rdiulist)

        for dport, rportlist in linked_dport_rport_table.items():
            dpphysical = dport.attrib("Physical")
            rrdiu_list = []
            drdiu_list = []
            if dport._elem.tag == "DataOutPort":
                harware = dport.getroot().attrib("Hardware")
                if "RDIU" in harware.upper():
                    drdiu_list.append(harware)
            else:
                dpphysical = dport.attrib("Physical")
                if(dpphysical is not None):
                    dport_hw: str = dport.getroot().attrib("Hardware")
                    dp_phys_port = dpphysical.split(".")[1]
                    srchw_list: List[str] = self._nettopo.out_hws(dport_hw)
                    drdiu_list = [srchw for srchw in srchw_list if self._nettopo.linkage(
                        dport_hw, srchw)["SrcPort"].find(dp_phys_port) > -1]
            for rport in rportlist:
                rpphysical = rport.attrib("Physical")
                if rpphysical is not None:
                    rp_hw: str = rport.getroot().attrib("Hardware")
                    rp_phys_port = rpphysical.split(".")[1]
                    srchw_list: List[str] = self._nettopo.in_hws(rp_hw)
                    rrdiu_list = [srchw for srchw in srchw_list if self._nettopo.linkage(
                        srchw, rp_hw)["DstPort"].find(rp_phys_port) > -1]

                for rdiu in (set(rrdiu_list) | set(drdiu_list)):
                    if rdiu not in rgw_linked_dport_rport_list_map:
                        continue
                    rgw_linked_dport_rport_list_map[rdiu].append(
                        (dport, rport))

        rgw_linked_dport_rport_table: Dict[str, Dict[x3, List[x3]]] = dict(
            (rdiu, dict()) for rdiu in rdiulist)
        for rdiu, dport_rport_list in rgw_linked_dport_rport_list_map.items():
            rgw_linked_dport_rport_table[rdiu] = fold_tuplelist(dport_rport_list)

        return rgw_linked_dport_rport_table


    def _port_parent(self, subelem: x3) -> Optional[x3]:
        """Recursively get parent element to root if not found supported ports type
        """
        def port_parent_internal(elem: x3) -> Optional[x3]:
            if elem.tag in frozenset(['HFQueuingPort', 'HFSamplingPort', 'A653SamplingPort', 'A653QueuingPort',
                                      'A429Port', 'RS422Port', 'CANPort', 'AnalogPort']):
                return elem
            if elem.parent() != None:
                return port_parent_internal(elem.parent())
            else:
                return None

        port = port_parent_internal(subelem)
        if port is None:
            qlog.error("port parent not found {}".format(
                {"elem": subelem.attrib("Guid")}))
            return None
        return port
