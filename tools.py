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

from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

from quixote.core import qlog
from x3 import x3

from common.utility import XmlElemPuller, XmlFilePuller

xmlpuller = XmlFilePuller(cachesize=2000)
xmlelempuller = XmlElemPuller(xmlpuller, cachesize=4000)


def reverse_fold_tuplelist(tuple_list: List[Tuple[Hashable, Any]]) -> Dict[Hashable, List[Any]]:
    """
    Fold tuple list to dictionary

    Parameter
    ---------
    tuple_list : 
    """
    retval: Dict[Hashable, List[Any]] = dict()
    for x, y in tuple_list:
        if y not in retval:
            retval[y] = [x]
        else:
            retval[y].append(x)
    return retval


def fold_tuplelist(tuple_list: List[Tuple[Hashable, Any]]) -> Dict[Hashable, List[Any]]:
    """
    Fold tuple list to dictionary

    Parameter
    ---------
    tuple_list : 
    """
    retval: Dict[Hashable, List[Any]] = dict()
    for x, y in tuple_list:
        if x not in retval:
            retval[x] = [y]
        else:
            retval[x].append(y)
    return retval


def port_physical_name(port: x3, default=None, *, porttags: FrozenSet[str]):
    if port.tag not in porttags:
        qlog.error("port tag error, Unsupported type, you should fix it {}".format(
            {"port-guid": port, "tag": port.tag}))
        return default
    #!if
    phyname = port.attrib("Physical")
    if not phyname:
        qlog.error("port error, it has no attribute named Physical {}".format(
            {"port-guid": port.attrib("Guid")}))
        return default
    #!if
    return phyname


def elem_only_child(elem: x3, default=None):
    if len(elem) != 1:
        qlog.error("only child error, elem length is not 1 {}".format(
            {"node-guid": elem.attrib("Guid")}))
        return default
    return elem[0]


def elem_app_name(elem: x3, default=None):
    name = elem._elem.getroottree().getroot().get("Name")
    if not name:
        qlog.error("app name error, it has no root's attribute named Name {}".format(
            {"elem-guid": elem.attrib("Guid")}))
    return name

def elem_hw_name(elem: x3, default=None):
    Hardware = elem._elem.getroottree().getroot().get("Hardware")
    if not Hardware:
        qlog.error("Hardware  error, it has no root's attribute named Name {}".format(
            {"elem-guid": elem.attrib("Guid")}))
    return Hardware

def elem_port(elem: x3, default=None):
    if not elem:
        return None
    if elem.tag in  ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort", "A429Port", "CANPort", "RS422Port"]:
        return elem
    return elem_port(elem.parent())


import uuid
UD = 'Undefined'
def remove_guid_recursive(elem: x3):
    attri_set = set()
    for attri, value in elem._elem.items():
        attri_set.add(attri)
    if "Guid"  in attri_set:
        elem['Guid'] = UD
    for x in elem:
        remove_guid_recursive(x)

def set_guid_recursive( elem: x3):
    attri_set = set()
    for attri, value in elem._elem.items():
        attri_set.add(attri)
    if "Guid" in attri_set:
        elem['Guid'] = 'a'+str(uuid.uuid4())+'a'
    for x in elem:
        set_guid_recursive(x)

from copy import copy, deepcopy
def a664ports_group_by_sameRxHw(rgw_a664portlist,icdreader):
    a664port_rxport_rp_table = dict()
    for rgw_a664port in rgw_a664portlist:    
        if rgw_a664port not in a664port_rxport_rp_table:
            a664port_rxport_rp_table[rgw_a664port] = dict()

        for gw_ref in x3(rgw_a664port).selectall(".//Gw_Pub_Ref"): 
            rp = x3(icdreader.getelem(gw_ref.attrib("DestGuid")))
            rport = elem_port(rp)            
            if rport not in a664port_rxport_rp_table[rgw_a664port]:
                a664port_rxport_rp_table[rgw_a664port][rport] = []
            a664port_rxport_rp_table[rgw_a664port][rport].append(gw_ref)
        #!for
    #!for
            
    same_rxhw_a664port_rport_dict = dict()
    for a664port,rxport_rp_table in a664port_rxport_rp_table.items():
        rxhw_set = set()
        for rport,gw_ref_list in rxport_rp_table.items():
            rxhw = elem_hw_name(rport) 
            if rxhw not in rxhw_set:
                rxhw_set.add(rxhw)
            else:
                if a664port not in same_rxhw_a664port_rport_dict:
                    same_rxhw_a664port_rport_dict[a664port] = []
                same_rxhw_a664port_rport_dict[a664port].append(rport)
                #!for
            #!else
        #!for
    #!for


    def sort_rxport_hw(rport_list):
        group_hw_dict = dict()
        exrport_list = []
        for rport in rport_list:
            rxhw = elem_hw_name(rport)
            if rxhw not in group_hw_dict:
                group_hw_dict[rxhw] = rport
                print("111 " + rport.parent().attrib("Name") + "." + rport.attrib("Name") + " " + rport.attrib("Guid"))
            else:
                exrport_list.append(rport)
                print("222 " + rport.parent().attrib("Name") + "." + rport.attrib("Name") + " " + rport.attrib("Guid"))
        return group_hw_dict,exrport_list

    rgw_a664port_new_list = []
    for a664port,rport_list in same_rxhw_a664port_rport_dict.items():
        rxport_rp_table = a664port_rxport_rp_table[a664port]
        group1_hw_dict,exrport_list = sort_rxport_hw(rport_list)
        
        while len(group1_hw_dict)>0:
            a664port_new = deepcopy(a664port)
            rgw_a664port_new_list.append(a664port_new)

            gw_ref_guid_set = []
            for rport in group1_hw_dict.values():
                gw_ref_list = rxport_rp_table[rport]
                gw_ref_guid_set.extend([gw.attrib("DestGuid") for gw in gw_ref_list])

            for gw_ref in x3(a664port_new).selectall(".//Gw_Pub_Ref"):
                if gw_ref.attrib("DestGuid") in gw_ref_guid_set:
                    continue
                else:
                    gw_ref.remove()

            for gw_ref in x3(a664port).selectall(".//Gw_Pub_Ref"):
                if gw_ref.attrib("DestGuid") in gw_ref_guid_set:
                    gw_ref.remove()                          
                else:
                    continue
            #!for
            group1_hw_dict,exrport_list = sort_rxport_hw(exrport_list)
    #!for
    return rgw_a664port_new_list
