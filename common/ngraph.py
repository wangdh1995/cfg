

from typing import Dict, List

import networkx as nx
from graphviz import Digraph
from x3 import x3, x3_group,xml2tree
from tools import xmlpuller

SWITCH_HWType = ['ACS','ARS']

def fetch_hw_port_network(topo_root: x3):
    es_hwport_network_map:Dict[str,str] = dict()
    if topo_root is None:
        return es_hwport_network_map
        
    for endsystem in topo_root.selectall(".//EndSystem"):
        if endsystem.attrib("HwType") in ["ACS","ARS"]: 
            continue
        for AesPhysPort in endsystem.selectall(".//AesPhysPort"):
            port_name = endsystem.attrib("Name") + "."+AesPhysPort.attrib("Name")
            es_hwport_network_map[port_name] = AesPhysPort.attrib("Network")
    
    for Switch in topo_root.selectall(".//Switch"):
        Network = Switch.attrib("Network","")
        for AswPhysPort in Switch.selectall(".//AswPhysPort"):
            if "0" == AswPhysPort.attrib("Name"):
                continue
            linked_port = AswPhysPort.attrib("LinkedHwName") + "."+AswPhysPort.attrib("LinkedHwPort")
            if Network == "" or  Network == "-1":
                if linked_port in es_hwport_network_map:
                    linked_network = es_hwport_network_map[linked_port]
                    Network = linked_network
            if Switch.attrib("Name") + ".INTERNAL" not in es_hwport_network_map:
                es_hwport_network_map[Switch.attrib("Name") + ".INTERNAL"] = Network

            port_name = Switch.attrib("Name") + "."+AswPhysPort.attrib("Name")
            es_hwport_network_map[port_name] = Network

    return es_hwport_network_map

class NetworkGraph:
    """
    """
    @staticmethod
    def build_physgraph(topo) -> nx.DiGraph:
        # ========================================================
        # PLEASE DO NOT ATTEMPT TO SIMPLIFY THIS CODE.
        # KEEP THE SPACE SHUTTLE FLYING.
        # ========================================================
        DG = nx.DiGraph()
        if type(topo) is x3:
            topo_root = topo
        else:
            topo_root = x3(xmlpuller.get(topo))

        es_hwport_network_map = fetch_hw_port_network(topo_root)

        for endsystem in topo_root.selectall(".//EndSystem"):
            hw = endsystem.attrib("HwType")
            name = endsystem.attrib("Name")
            if hw in SWITCH_HWType:
                DG.add_node(name, **{"Type": "hardware/switch"})
            else:
                DG.add_node(name, **{"Type": "hardware/endsystem"})
        
        for switch in topo_root.selectall(".//Switch"):
            swit_name = switch.attrib("Name")     
            for aswphysport in switch.selectall(".//AswPhysPort"):
                port_name = aswphysport.attrib("Name")
                if port_name == "0":
                    continue
                linked_hwname = aswphysport.attrib("LinkedHwName")
                if linked_hwname == "":
                    continue
                linked_hwport = aswphysport.attrib("LinkedHwPort")
                hwport = linked_hwname + "." + linked_hwport
                edge: List[str] = [swit_name,linked_hwname]
                edge_attr: Dict[str, str] = {
                    "PhysProtocolType": "A664",
                    "SrcPort": port_name,
                    "DstPort": linked_hwport,
                    "NetWork":es_hwport_network_map[hwport]
                }
                inv_edge_attr: Dict[str, str] = {
                    "PhysProtocolType": "A664",
                    "SrcPort": linked_hwport,
                    "DstPort": port_name,
                    "NetWork":es_hwport_network_map[hwport]
                }
                DG.add_edge(*edge, **edge_attr)
                DG.add_edge(*reversed(edge), **inv_edge_attr)
        #!for
        return DG

    @staticmethod
    def visualize(dg, filename: str):
        g = Digraph('G', filename=filename+'.gv')
        g.attr(compound="true", concentrate="true", rankdir="LR")

        clusters = {}
        for node in dg.nodes():
            node_l = node.split('.')
            if len(node_l) == 2:
                if node_l[0] not in clusters:
                    clusters[node_l[0]] = []
                clusters[node_l[0]].append(node_l[1])
            else:
                clusters[node] = node
        #!for

        for key, vals in clusters.items():
            if isinstance(vals, list):
                with g.subgraph(name='cluster'+'_'+key) as c:
                    c.attr(style="filled,dashed",
                           fillcolor="lightgrey", label=key)
                    for n in vals:
                        if "switch" in dg.nodes[key+'.'+n]["Type"]:
                            c.node(key+'.'+n, shape="box",
                                   color="green", style="filled")
                        else:
                            c.node(key+'.'+n)
            else:
                if "switch" in dg.nodes[vals]["Type"]:
                    g.node(vals, shape="box", color="green", style="filled")
                elif "riu" in dg.nodes[key]["Type"]:
                    g.node(vals, shape="box",
                           color="deepskyblue", style="filled")
                else:
                    g.node(vals)

        a664_double_ended_set = set()
        for src, dst in dg.edges():
            if dg[src][dst]["PhysProtocolType"] in ["A664", "CAN"] and (dst, src) in a664_double_ended_set or (src, dst) in a664_double_ended_set:
                continue
            a664_double_ended_set.add((dst, src))
            a664_double_ended_set.add((src, dst))
            if dg[src][dst]["PhysProtocolType"] == "A429":
                g.edge(src, dst, label=str(
                    dg[src][dst]), fontsize="6", color="crimson")
            elif dg[src][dst]["PhysProtocolType"] == "CAN":
                g.edge(src, dst, label=str(
                    dg[src][dst]), fontsize="6", color="chocolate")
            elif dg[src][dst]["PhysProtocolType"] == "Analog":
                g.edge(src, dst, label=str(
                    dg[src][dst]), fontsize="6", color="purple")
            elif dg[src][dst]["PhysProtocolType"] == "A664":
                g.edge(src, dst, label=str(dg[src][dst]), fontsize="6")
            else:
                g.edge(src, dst, label=str(
                    dg[src][dst]), fontsize="6", color="orangered")
        #!for
        g.view()
