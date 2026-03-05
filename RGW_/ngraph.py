

from typing import Dict, List

import networkx as nx
from graphviz import Digraph
from x3 import x3, x3_group


class NetworkGraph:
    """
    """
    @staticmethod
    def build_physgraph(icdreader: "IcdReader") -> nx.DiGraph:
        # ========================================================
        # PLEASE DO NOT ATTEMPT TO SIMPLIFY THIS CODE.
        # KEEP THE SPACE SHUTTLE FLYING.
        # ========================================================
        DG = nx.DiGraph()

        for fpath in icdreader._xmltype_fpathlist_dict["GPNSU"]:
            gpnsu: x3 = x3(icdreader._xmlpuller.get(fpath).getroot())
            if "GPM" not in gpnsu.attrib("Name"):
                acs_name: str = gpnsu.attrib("Name")
                DG.add_node(acs_name, **{"Type": "hardware/switch"})
            #!for
            else:
                gpm_name: str = gpnsu.attrib("Name")
                DG.add_node(gpm_name, **{"Type": "hardware/gpm"})
            #!for
        #!for

        for fpath in icdreader._xmltype_fpathlist_dict["CCR"]:
            ccr: x3 = x3(icdreader._xmlpuller.get(fpath).getroot())
            acs_group: x3_group = ccr.selectall("ACS")
            for acs in acs_group:
                acs_name: str = '.'.join(
                    [ccr.attrib("Name"), acs.attrib("Name")])
                DG.add_node(acs_name, **{"Type": "hardware/switch"})
            #!for
            gpm_group: x3_group = ccr.selectall("GPM")
            for gpm in gpm_group:
                gpm_name: str = '.'.join(
                    [ccr.attrib("Name"), gpm.attrib("Name")])
                DG.add_node(gpm_name, **{"Type": "hardware/gpm"})
            #!for
        #!for

        for fpath in icdreader._xmltype_fpathlist_dict["CCR"]:
            lb_group: x3_group = x3(icdreader._xmlpuller.get(
                fpath).getroot()).selectall(".//LB")
            for lb in lb_group:
                port_ref_group: x3_group = lb.selectall("Port_Ref")
                if len(port_ref_group) != 2:
                    raise Exception(
                        "CCR LB has more than two <Port_Ref> elems")
                edge: List[str] = port_ref_group.map(
                    lambda x: '.'.join(x.attrib("Name").split(".")[:-1]))
                ports: List[str] = port_ref_group.map(
                    lambda x: x.attrib("Name").split(".")[-1])
                edge_attr: Dict[str, str] = {
                    "PhysProtocolType": lb.attrib("PhysProtocolType"),
                    "SrcPort": ports[0],
                    "DstPort": ports[1]
                }
                inv_edge_attr: Dict[str, str] = {
                    "PhysProtocolType": lb.attrib("PhysProtocolType"),
                    "SrcPort": ports[1],
                    "DstPort": ports[0]
                }
                DG.add_edge(*edge, **edge_attr)
                DG.add_edge(*reversed(edge), **inv_edge_attr)
            #!for
        #!for

        # ========================================================
        # ARS
        # ========================================================
        for fpath in icdreader._xmltype_fpathlist_dict["ARS"]:
            ars: x3 = x3(icdreader._xmlpuller.get(fpath).getroot())
            ars_name: str = ars.attrib("Name")
            DG.add_node(ars_name, **{"Type": "hardware/switch"})
        #!for
        # ========================================================
        # Others
        # ========================================================
        for fpath in icdreader._xmltype_fpathlist_dict["LRU"] + icdreader._xmltype_fpathlist_dict["RIU"]:
            # NetworkGraph._add_hw_node(icdreader, DG, fpath)
            es = x3(icdreader._xmlpuller.get(fpath).getroot())
            es_name: str = es.attrib("Name")
            es_type: str = es.tag
            DG.add_node(es_name, **{"Type": "hardware/%s" % es_type.lower()})

        # ========================================================
        # Build edges
        # ========================================================
        for fpath in icdreader._xmltype_fpathlist_dict["LogicalBuses"]:
            # A664 links
            lb_group: x3_group = x3(icdreader._xmlpuller.get(fpath).getroot()).selectall(".//LB") \
                .filter(lambda lb: lb.attrib("PhysProtocolType") == "A664")  # type: ignore
            for lb in lb_group:
                port_ref_group: x3_group = lb.selectall("Port_Ref")
                if len(lb) != 2:
                    print("CCR LB has more than two <Port_Ref> elems: " + lb.attrib("Guid"))
                    continue
                    # raise Exception(
                    #     "CCR LB has more than two <Port_Ref> elems")
                edge: List[str] = port_ref_group.map(
                    lambda x: '.'.join(x.attrib("Name").split(".")[:-1]))
                ports: List[str] = port_ref_group.map(
                    lambda x: x.attrib("Name").split(".")[-1])
                edge_attr: Dict[str, str] = {
                    "PhysProtocolType": lb.attrib("PhysProtocolType"),
                    "SrcPort": ports[0],
                    "DstPort": ports[1]
                }
                inv_edge_attr: Dict[str, str] = {
                    "PhysProtocolType": lb.attrib("PhysProtocolType"),
                    "SrcPort": ports[1],
                    "DstPort": ports[0]
                }
                DG.add_edge(*edge, **edge_attr)
                DG.add_edge(*reversed(edge), **inv_edge_attr)
            #!for

            # None A664 links
            # CAN goes both way
            lb_no664_group: x3_group = x3(icdreader._xmlpuller.get(fpath).getroot()).selectall(".//LB") \
                .filter(lambda lb: lb.attrib("PhysProtocolType") in ["CAN","RS422"])
            for lb in lb_no664_group:
                port_ref_group: x3_group = lb.selectall("Port_Ref")
                src = None
                if lb.attrib("PhysProtocolType") in ["CAN","RS422"]:
                    rdiu_port: List[x3] = [
                        port_ref for port_ref in port_ref_group if "RIU" == x3(icdreader.getelem(port_ref.attrib("Guid"))).getroot().tag]
                    if len(rdiu_port) != 1:
                        # raise Exception("RDIU PORT IN LB MORE THAN 1 !")
                        print("lb rdiu port nums = {}".format(len(rdiu_port)))
                        continue
                    src = rdiu_port[0].attrib("Name")
                    dst_ports: List[x3] = [
                        port_ref for port_ref in port_ref_group if "RIU" != x3(icdreader.getelem(port_ref.attrib("Guid"))).getroot().tag]
                    dst_list: List[str] = [dst_port.attrib(
                        "Name") for dst_port in dst_ports]

                if src is None:
                    print("There is no source port under <LB> {}".format(
                        lb.attrib("Name")))
                    continue

                srchw_name = src.split(".")[0]
                for dst in dst_list:
                    dsthw_name = dst.split(".")[0]
                    edge_attr: Dict[str, str] = {
                        "PhysProtocolType": lb.attrib("PhysProtocolType"),
                        "SrcPort": src.split(".")[-1],
                        "DstPort": dst.split(".")[-1]
                    }
                    inv_edge_attr: Dict[str, str] = {
                        "PhysProtocolType": lb.attrib("PhysProtocolType"),
                        "SrcPort": dst.split(".")[-1],
                        "DstPort": src.split(".")[-1]
                    }
                    DG.add_edge(srchw_name, dsthw_name, **edge_attr)
                    DG.add_edge(dsthw_name, srchw_name, **inv_edge_attr)
                #!for

            # A429 / Analog
            lb_no664_group: x3_group = x3(icdreader._xmlpuller.get(fpath).getroot()).selectall(".//LB") \
                .filter(lambda lb: lb.attrib("PhysProtocolType").strip() in ["A429", "Analog"])
            for lb in lb_no664_group:
                port_ref_group: x3_group = lb.selectall("Port_Ref")
                src = None
                if lb.attrib("PhysProtocolType").strip() in ["A429", "Analog"]:
                    dst_list: List[str] = []
                    for port_ref in port_ref_group:
                        if port_ref.attrib("Guid") is None:
                            continue
                        if icdreader.getelem(port_ref.attrib("Guid")) is None:
                            print("There is no define of Port_Ref " + port_ref.attrib("Name") + " " + port_ref.attrib("Guid"))
                            continue
                        port = icdreader.getclselem(icdreader.getelem(
                            port_ref.attrib("Guid")).attrib["GuidDef"])
                        # print(port_ref.attrib("Guid"))
                        if port is None:
                            continue
                        if x3(port).attrib("Direction") is None:
                            continue
                        direction: str = port.attrib["Direction"]
                        if "Source" == direction and src is None:       # glzhu modify, 2021-1-5, add print when more than one srcPort in one LB
                            src = port_ref.attrib("Name")
                        elif "Destination" == direction:
                            dst_list.append(port_ref.attrib("Name"))
                        else:
                            print("More than one Source Port: " + src + "  " + port_ref.attrib("Name"))
                        # print(src)
                    #!for
                if src is None:
                    print("There is no source port under <LB> {}".format(
                        lb.attrib("Name")))
                    continue
                srchw_name = src.split(".")[0]
                for dst in dst_list:
                    dsthw_name = dst.split(".")[0]
                    edge_attr: Dict[str, str] = {
                        "PhysProtocolType": lb.attrib("PhysProtocolType"),
                        "SrcPort": src.split(".")[-1],
                        "DstPort": dst.split(".")[-1]
                    }

                    if DG.has_edge(srchw_name, dsthw_name):
                        old_edge_attr = DG[srchw_name][dsthw_name]
                        edge_attr["SrcPort"] = edge_attr["SrcPort"] + \
                            ";" + old_edge_attr["SrcPort"]
                        edge_attr["DstPort"] = edge_attr["DstPort"] + \
                            ";" + old_edge_attr["DstPort"]
                        DG.add_edge(srchw_name, dsthw_name, **edge_attr)
                    else:
                        DG.add_edge(srchw_name, dsthw_name, **edge_attr)
                #!for

            # Unsupported physical port til now
            lb_no664_group: x3_group = x3(icdreader._xmlpuller.get(fpath).getroot()).selectall(".//LB") \
                .filter(lambda lb: lb.attrib("PhysProtocolType").strip() not in ["A664", "CAN", "A429", "Analog","RS422"])
            for lb in lb_no664_group:
                print("Unsupported port type {} Guid:{}".format(
                    lb.attrib("PhysProtocolType"), lb.attrib("Guid")))
                continue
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
