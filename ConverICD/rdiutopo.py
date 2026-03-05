
from typing import Dict, List, Set
from lxml import etree
from x3 import x3
from RGW_ import icdfiles

        
def xcreate_rdiu_physports(icdreader, nettopo, riu_elem: x3):
    linked_hw_list:List[str] = []
    rdiu_name = riu_elem.attrib("Name")
    rdiu_elem = etree.Element("Rdiu")
    rdiu_elem.attrib["Name"] = rdiu_name

    # physports_elem = etree.Element("A429Ports")
    # rdiu_elem.append(physports_elem)

    a429_rx_id   = 1000
    a429_tx_id   = 1100
    rs422_id     = 3000
    disc_rx_id   = 5000
    disc_tx_id   = 5100
    analog_rx_id = 6000
    analog_tx_id = 6100
    
    for port in riu_elem.selectall("A429PhysPort") + riu_elem.selectall("RS422PhysPort") + riu_elem.selectall("AnalogPhysPort"):
        a429PhysPortCls = x3(icdreader.getclselem(port.attrib("GuidDef")))
        direction = a429PhysPortCls.attrib("Direction")
        analogPortType = a429PhysPortCls.attrib("AnalogPortType")
        
        if port.tag == "A429PhysPort":
            a429port_elem = etree.Element("A429Port")
            if direction == "Source":
                a429_tx_id += 1
                a429port_elem.attrib["PortID"] = str(a429_tx_id)
            else:
                a429_rx_id += 1
                a429port_elem.attrib["PortID"] = str(a429_rx_id)
        elif port.tag == "RS422PhysPort":
            a429port_elem = etree.Element("RS422Port")
            rs422_id += 1
            a429port_elem.attrib["PortID"] = str(rs422_id)
        elif port.tag == "AnalogPhysPort" and analogPortType == "Discrete":
            a429port_elem = etree.Element("DISCPort")
            if direction == "Source":
                disc_tx_id += 1
                a429port_elem.attrib["PortID"] = str(disc_tx_id)
            else:
                disc_rx_id += 1
                a429port_elem.attrib["PortID"] = str(disc_rx_id)
        elif port.tag == "AnalogPhysPort" and analogPortType == "Analog":
            a429port_elem = etree.Element("AnalogPort")
            if direction == "Source":
                analog_tx_id += 1
                a429port_elem.attrib["PortID"] = str(analog_tx_id)
            else:
                analog_rx_id += 1
                a429port_elem.attrib["PortID"] = str(analog_rx_id)
        
        rdiu_elem.append(a429port_elem)

        a429port_elem.attrib["Name"] = port.attrib("Name")
        a429port_elem.attrib["Direction"] = direction

        # RDIU Send
        out_hw_list: List[str] = nettopo.out_hws(rdiu_name)        
        outport_hw_list = [(out_hw, nettopo.linkage(rdiu_name, out_hw)["DstPort"], nettopo.linkage(rdiu_name, out_hw)["SrcPort"].split(";").index(port.attrib("Name")))
                           for out_hw in out_hw_list if port.attrib("Name") in nettopo.linkage(rdiu_name, out_hw)["SrcPort"].split(";")]

        # RDIU Recv, only DAG
        if port.tag == "A429PhysPort" or port.tag == "AnalogPhysPort":
            out_hw_list: List[str] = nettopo.in_hws(rdiu_name)
            # [print(nettopo.linkage(out_hw, rdiu_name)["SrcPort"]) 
            #     for out_hw in out_hw_list if len(nettopo.linkage(out_hw, rdiu_name)["SrcPort"].split(";")) > 1]
            outport_hw_list = outport_hw_list + [(out_hw, nettopo.linkage(out_hw, rdiu_name)["SrcPort"], nettopo.linkage(out_hw, rdiu_name)["DstPort"].split(";").index(port.attrib("Name")))
                            for out_hw in out_hw_list if port.attrib("Name") in nettopo.linkage(out_hw, rdiu_name)["DstPort"].split(";")]
        
        for lhw, lhw_port, ind in outport_hw_list:
            linked_hw = etree.Element("LinkedHw")
            linked_hw.attrib["Name"] = lhw
            linked_hw.attrib["Port"] = lhw_port.split(";")[ind]
            linked_hw_list.append(lhw)

            a429port_elem.append(linked_hw)
    # !for
    return rdiu_elem, linked_hw_list


def xcreate_rdiu_linked_hw(icdreader, nettopo) -> etree._Element:
    linked_hw_list:List[str] = []
    rdius_elem = etree.Element("Rdius")
   
    for fpath in icdreader.xmltype_fpathlist_dict["RIU"]:
        riu: x3 = x3(icdreader.get(fpath).getroot())
        rdiu_elem, rdiu_linked_hw_list = xcreate_rdiu_physports(icdreader, nettopo, riu)
        rdius_elem.append(rdiu_elem)
        linked_hw_list += rdiu_linked_hw_list
    #!for
    return rdius_elem, linked_hw_list


def xcreate_lrus(icdreader, rdiu_linked_hw_Set:Set[str]) -> etree._Element:
    lrus_elem = etree.Element("Lrus")
    riu_lru_name_dict:Dict[str,x3] = dict()
    for lru_file in icdreader.xmltype_fpathlist_dict["LRU"]:
           root: x3 = x3(icdreader.get(lru_file).getroot())
           riu_lru_name_dict[root.attrib("Name")] = root

    for link_name in rdiu_linked_hw_Set:
        if link_name not in riu_lru_name_dict:
            continue
        riu = riu_lru_name_dict[link_name]

        lru_elem = etree.Element("Lru")
        lrus_elem.append(lru_elem)

        lru_elem.attrib["Name"] = riu.attrib("Name")

        for port in riu.selectall("A429PhysPort") + riu.selectall("RS422PhysPort") + riu.selectall("AnalogPhysPort"):
            physportcls =  x3(icdreader.getclselem(port.attrib("GuidDef")))
            physport_elem = etree.Element("PhysPort")
            lru_elem.append(physport_elem)

            physport_elem.attrib["Name"] = port.attrib("Name")
            physport_elem.attrib["Direction"] = physportcls.attrib("Direction")
           
    #!for
    return lrus_elem


def buid_rdiutopo(icd_dir:str):

    icdreader: icdfiles.IcdReader = icdfiles.IcdReader(icd_dir)
    nettopo = icdfiles.NetworkTopo(icdreader.getphysgraph())

    # graph = icdreader.getphysgraph()
    # icdfiles.view_phygraph(graph, "AG600")

    rdiutopo_elem = etree.Element("RdiuTopo")

    # create rdius
    rdius_elem, rdiu_linked_hw_list = xcreate_rdiu_linked_hw(icdreader, nettopo)
    rdiutopo_elem.append(rdius_elem)
    # create lrus
    rdiutopo_elem.append(xcreate_lrus(icdreader, set(rdiu_linked_hw_list)))
    # return buid_rdiutopo_elem(icd_dir, icdreader, rdiutopo_elem)
    return rdiutopo_elem
