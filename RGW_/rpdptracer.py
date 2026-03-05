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

from quixote.core import QNode, qlog
from x3 import x3, x3_group

from tools import fold_tuplelist, xmlelempuller, xmlpuller


class RPDPTracer(QNode):
    """Trace back RP/Pub_Ref to sending point DP or parent data structure
    # --- Prerequisites
    # --------------------------------------------------------------------------------------------------------------------------- 
    # [ ** Source XML element structure ** ]                       | [** Destination XML element structure ** ]                   
    # --------------------------------------------------------------------------------------------------------------------------- 
    # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
    #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
    #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
    #           <DP>[+]                         <DP>[+]            |
    #  --------------------------------------------------------------------------------------------------------------------------- 
    #  [ ** Convert to structure below ** ]     
    #  --------------------------------------------------------------------------------------------------------------------------- 
    # <HFSamplingPort | HFQueuingPort>       <-----   Rule 1: Determined by Destination element XXSamplingPort or XXQueuingPort then copy corresponding attribs from its class definition
    #   <A664Message>[1]                     <-----   Rule 2: Each port has one and only one A664Message convert from A429Channel or RS422Message
    #     <DS>[+]                            <-----   Rule 3: Wrap each A429Word or RS422Word into a DS, just a wrapper  <---->  Rule 3.1: (Issue: 2018-02-15-1)
    #       <A429Word | RS422Word>[1]        <-----   Rule 4: Copy from A429Word or RSSWord
    #         <DP>[+]                        <-----   Rule 5: Copy from A429Word or RSSWord 's DP children
    #           <GW_Pub_Ref>[*]              <-----   Rule 6: Refering to "elem_deltas"(one src DP to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
    #         </DP>
    #         <GW_Pub_Ref>[*]                <-----   Rule 7: Refering to "elem_deltas"(one src A429Word or RS422Word to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
    #         <Copy_Ref>[1]                  <-----   Rule 8: Each A429Word or RS422Word has one and only one Copy_Ref copied then converted from its class definition
    #         ------
    #     <DS Name="FSSX">[+]                <-----   Rule 10: FSS generation rules

    # Rule 11: RS422 Port Merge To One if they has DP send to same destination port.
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
    A429DP_TO_A664RP = 1
    RS422DP_TO_A664RP = 2
    A825DP_TO_A664RP = 3
    ANALOGDP_TO_A664RP = 4
    A664DP_TO_LOWSPEEDRP = 5
    A429DP_TO_A429RP = 6

    def __init__(self):
        super().__init__()

        # [app type fpath appclass classtype classfpath]
        self.qin.app_type_class_fpathlist:  List[Tuple[str, str, str, str, str, str]] = [
        ]
        #
        self.qout.dpe_rp_table: Dict[x3, List[x3]] = {}
        #
        self.qout.linked_dport_rport_table: Dict[x3, List[x3]] = {}

        # emb_rp_dp_table->Dict[emb_ref,list[ rp,list[dp] ]
        self.qout.emb_rp_dp_table: Dict[str, List[x3,List[x3] ]] = {}
        
        self.__Protocol = self.A429DP_TO_A664RP

    def setProtocol(self, protocol_type: int):
        self.__Protocol = protocol_type

    def update(self):

        app_fpathmap = dict((app, fpath) for app, _, fpath,
                            *__ in self.qin.app_type_class_fpathlist)
        rp_app_fpathlist = [fpath for app, _, fpath,
                            *__ in self.qin.app_type_class_fpathlist]

        self.qout.dpe_rp_table = self._dp_rplist_map(rp_app_fpathlist,
                                                     app_fpathmap=app_fpathmap,
                                                     dp_porttype=self.__Protocol)

        dport_rport_table: Dict[x3, Dict[x3,List[x3]]] = self._dport_rportlist_map(
            self.qout.dpe_rp_table)

        # @Nezha: I dont think ICD will have problems with such hardware which has no LogicBuses link...
        # self.qout.linked_dport_rport_table = self._filter_unconneted_port(self.var.dport_rport_table, self.qin.hw_has_lb_set)
        self.qout.linked_dport_rport_table = dport_rport_table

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
        support_porttags = frozenset(['HFQueuingPort', 'HFSamplingPort', 'A653SamplingPort', 'A653QueuingPort',
                                    'A429Port', 'RS422Port', 'CANPort', 'AnalogPort','DataOutPort'])
                                     # here goes filter part
        if dp_porttype == RPDPTracer.A429DP_TO_A664RP:
            dporttype = frozenset(["A429Port"])
            rporttype = frozenset(
                ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.RS422DP_TO_A664RP:
            dporttype = frozenset(["RS422Port"])
            rporttype = frozenset(
                ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.A825DP_TO_A664RP:
            dporttype = frozenset(["CANPort"])
            rporttype = frozenset(
                ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.ANALOGDP_TO_A664RP:
            dporttype = frozenset(["AnalogPort","DataOutPort"])
            rporttype = frozenset(
                ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
        elif dp_porttype == RPDPTracer.A664DP_TO_LOWSPEEDRP:
            dporttype = frozenset(
                ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"])
            rporttype = frozenset(
                ["A429Port", "CANPort",  "AnalogPort","RS422Port"])
        elif dp_porttype == RPDPTracer.A429DP_TO_A429RP:
            dporttype = frozenset(["A429Port"])
            rporttype = frozenset(["A429Port"])

        def find_dp(rp_pubref: x3):
            src_app = rp_pubref.attrib(
                "SrcName")[:rp_pubref.attrib("SrcName").find('.')]
            if src_app not in app_fpathmap:
                return None
            src_app_fpath = app_fpathmap[src_app]
            # src_elem can be DP | Word | DS | Message..
            src_elem = xmlelempuller.get(
                src_app_fpath, rp_pubref.attrib("SrcGuid"))
            if src_elem is None:
                return None
            return (x3(src_elem), rp_pubref.parent())
        
        def find_rp_dp_in_emb(rp_pubref: x3):
            src_app = rp_pubref.attrib(
                "SrcName")[:rp_pubref.attrib("SrcName").find('.')]
            if src_app not in app_fpathmap:
                return None
            src_app_fpath = app_fpathmap[src_app]
            # src_elem can be DP | Word | DS | Message..
            src_elem = xmlelempuller.get(
                src_app_fpath, rp_pubref.attrib("SrcGuid"))
            return (rp_pubref.parent(),x3(src_elem))


        rp_app_rootlist = [xmlpuller.get(fpath).getroot()
                           for fpath in rp_app_fpathlist]
        emb_dp_rp_tuple_dict:Dict[str,Tuple[x3,x3]] = dict()
        if dp_porttype == RPDPTracer.ANALOGDP_TO_A664RP:
            rp_pubref_grouplist = []
            rp_grouplist = [x3(rp_app_root).selectall(
                ".//RP") for rp_app_root in rp_app_rootlist]
            for rp_group in rp_grouplist:
                for rp in rp_group:
                    emb_ref_group = rp.selectall("Emb_Ref")
                    if len(emb_ref_group) == 0:
                        pubrefs = rp.selectall("Pub_Ref")
                        rp_pubref_grouplist.append(pubrefs)
                    else:
                        rp_pubref_grouplist.append(emb_ref_group)
                        for emb_ref in emb_ref_group:
                            for dp_ref in rp.selectall("Pub_Ref"):
                                rp_dp_tuple = find_rp_dp_in_emb(dp_ref)
                                if rp_dp_tuple is None:
                                    continue
                                if self._port_parent(rp_dp_tuple[1],porttags=support_porttags).tag not in dporttype:    
                                    continue    
                                if self._port_parent(rp_dp_tuple[0],porttags=support_porttags).tag not in rporttype:    
                                    continue                   
                                if emb_ref.attrib("SrcGuid") not in  emb_dp_rp_tuple_dict:
                                    emb_dp_rp_tuple_dict[emb_ref.attrib("SrcGuid")] = []
                                emb_dp_rp_tuple_dict[emb_ref.attrib("SrcGuid")].append(rp_dp_tuple)
        else:
            rp_pubref_grouplist = [x3(rp_app_root).selectall(
                ".//RP/Pub_Ref") for rp_app_root in rp_app_rootlist]

        #整理emb的guid对应的rp->dp
        for emb_guid,dp_rp_tuple_lit in emb_dp_rp_tuple_dict.items():
            self.qout.emb_rp_dp_table[emb_guid] = fold_tuplelist(dp_rp_tuple_lit)

        all_dpe_rp_list: List[Tuple[x3, x3]] = []
        for rp_pubref_group in rp_pubref_grouplist:
            # [(DP|Word|DS|Message.., RP)]
            dpe_rp_list: List[Tuple[x3, x3]] = rp_pubref_group.map(find_dp)
            dpe_rp_list = list(filter(lambda x: x is not None, dpe_rp_list))
            all_dpe_rp_list.extend(dpe_rp_list)

       

    

        filtered_dp_rplist: List[Tuple[x3, x3]] = []
        for dpe, rpe in all_dpe_rp_list:
            dport = self._port_parent(dpe, porttags=support_porttags)
            if dport and dport.tag not in dporttype:
                continue
            rport = self._port_parent(rpe, porttags=support_porttags)
            if rport and rport.tag not in rporttype:
                continue
            filtered_dp_rplist.append((dpe, rpe))
        #!for
        return fold_tuplelist(filtered_dp_rplist)

    def _port_parent(self, subelem: x3, *, porttags: FrozenSet[str]) -> Optional[x3]:
        """Recursively get parent element to root if not found supported ports type
        """
        def port_parent_internal(elem: x3) -> Optional[x3]:
            if elem.tag in porttags:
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

    def _dport_rportlist_map(self, dpe_rp_table: Dict[x3, List[x3]]) -> Dict[x3, List[x3]]:
        porttags = frozenset(['HFQueuingPort', 'HFSamplingPort',
                              'A429Port', 'RS422Port',
                              'A653SamplingPort', 'A653QueuingPort',
                              'CANPort', 'AnalogPort','DataOutPort'])

        dport_rport_table: Dict[x3, List[x3]] = {}
        for dpe, rplist in dpe_rp_table.items():
            dport: Optional[x3] = self._port_parent(dpe, porttags=porttags)
            if not dport:
                continue
            rport_set: Set[x3] = set(self._port_parent(
                rp, porttags=porttags) for rp in rplist)

            if dport not in dport_rport_table:
                dport_rport_table[dport] = list(rport_set - {None})
            else:
                dport_rport_table[dport].extend(list(rport_set - {None}))
        #!for
        for key in dport_rport_table.keys():
            dport_rport_table[key] = list(set(dport_rport_table[key]))
        return dport_rport_table

    def _filter_unconneted_port(self, dport_rport_table: Dict[x3, List[x3]], hw_has_lb_set: Set[str]) -> Dict[x3, List[x3]]:
        filtered_dport_rport_table:  Dict[x3, List[x3]] = {}
        for dport, rportlist in dport_rport_table.items():
            if dport._elem.getroottree().getroot().get("Hardware").split(".")[-1] not in hw_has_lb_set:
                continue
            filtered_dport_rport_table[dport] = []
            for rport in rportlist:
                if rport._elem.getroottree().getroot().get("Hardware").split(".")[-1] not in hw_has_lb_set:
                    continue
                filtered_dport_rport_table[dport].append(rport)
            if len(filtered_dport_rport_table[dport]) == 0:
                del filtered_dport_rport_table[dport]

        return filtered_dport_rport_table
