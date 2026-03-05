import os
import re
from typing import List, Tuple
import time
from lxml import etree
from quixote.core import QNode
from x3 import x3, x3_group, xml2file
from tools import xmlelempuller, xmlpuller
from .rdiucfgelemdefs import *

class RDIUConfig(QNode):
    def __init__(self, *, version: str, outdir: str):
        super().__init__()
        # [HW_NAME, HW_TAG, HW_FPATH, HWCLS_NAME, HWCLS_TAG, HWCLS_FPATH]
        self.const.outdir: str = outdir
        self.const.version: str = version
        self.qin.hw_type_class_fpath_list: List[Tuple[str, str, str, str, str, str]] = [
        ]
        self.var.riu_riucls_fpath_list: List[Tuple[str, str]] = []

    def update(self) -> bool:
        self.var.riu_riucls_fpath_list = list(
            filter(lambda x: x[1] == "RIU", self.qin.hw_type_class_fpath_list))
        # self.make_analogioconfig_file(os.path.join(
        #     self.const.outdir, "AnalogIOConfig." + self.const.version + ".xml"))
        # self.make_digitalioconfig_file(os.path.join(
        #     self.const.outdir, "DigitalIOConfig." + self.const.version + ".xml"))
        self.make_analogioconfig_file(os.path.join(self.const.outdir, "AnalogIOConfig.xml"))
        self.make_digitalioconfig_file(os.path.join(self.const.outdir, "DigitalIOConfig.xml"))
        # self.make_gatewayconfig_file(os.path.join(self.const.outdir, "GatewayConfiguration." + self.const.version + '.xml'))
        return True

    def make_gatewayconfig_file(self, fpath: str):
        gatewayconfig = GatewayConfig()
        gatewayconfig.InputCRC32 = "9DEEF220"
        gatewayconfig.OutputCRC32 = "FFFFFFFF"
        gatewayconfig_elem = etree.Element(
            GatewayConfig.__name__, gatewayconfig.toOrderedDict())

        version_info = Version_Info()
        version_info.Part_Number = "CAAC-AIOC-005-004-01"
        version_info.Release_Date = time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) )
        version_info.Version = self.const.version
        version_info_elem = etree.Element(
            Version_Info.__name__, version_info.toOrderedDict())
        gatewayconfig_elem.append(version_info_elem)

    def make_analogioconfig_file(self, fpath: str):
        analogioconfig = AnalogIOConfig()
        analogioconfig.InputCRC32 = "9DEEF220"
        analogioconfig.OutputCRC32 = "FFFFFFFF"
        analogioconfig_elem = etree.Element(
            AnalogIOConfig.__name__, analogioconfig.toOrderedDict())

        version_info = Version_Info()
        version_info.Part_Number = "CAAC-AIOC-005-004-01"
        version_info.Release_Date = time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) )
        version_info.Version = self.const.version
        version_info_elem = etree.Element(
            Version_Info.__name__, version_info.toOrderedDict())
        analogioconfig_elem.append(version_info_elem)

        for riu, tag, riupath, riucls, clstag, riuclsfapth in sorted(self.var.riu_riucls_fpath_list):
            unit_elem: etree._Element = self._xcreate_analog_unit(
                riu, riupath, riuclsfapth)
            analogioconfig_elem.append(unit_elem)
        #!for
        xml2file(analogioconfig_elem, fpath)
        print("Write to file: {}".format(fpath))

    def make_digitalioconfig_file(self, fpath: str):
        digitalioconfig = DigitalIOConfig()
        digitalioconfig.InputCRC32 = "9DEEF220"
        digitalioconfig.OutputCRC32 = "FFFFFFFF"
        digitalioconfig_elem = etree.Element(
            DigitalIOConfig.__name__, digitalioconfig.toOrderedDict())

        version_info = Version_Info()
        version_info.Part_Number = "CAAC-AIOC-005-004-01"
        version_info.Release_Date = time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) )
        version_info.Version = self.const.version
        version_info_elem = etree.Element(
            Version_Info.__name__, version_info.toOrderedDict())
        digitalioconfig_elem.append(version_info_elem)

        for riu, tag, riupath, riucls, clstag, riuclsfapth in sorted(self.var.riu_riucls_fpath_list):
            unit_elem: etree._Element = self._xcreate_digital_unit(
                riu, riupath, riuclsfapth)
            digitalioconfig_elem.append(unit_elem)
        #!for
        xml2file(digitalioconfig_elem, fpath)
        print("Write to file: {}".format(fpath))

    def _xcreate_digital_unit(self, rdiu: str, riu_fpath: str, riucls_fpath: str) -> etree._Element:
        # pattern = re.compile(r"([0-9]+)$")
        riu_root = xmlpuller.get(riu_fpath).getroot()
        canport_group: x3_group = x3(riu_root).selectall("CANPhysPort")
        a429port_group: x3_group = x3(riu_root).selectall('A429PhysPort')
        rs422port_group: x3_group = x3(riu_root).selectall('RS422PhysPort')
        # a717port_group: x3_group = x3(riu_root).selectall('A717Port')

        unit = Unit()
        # unit.Config_Pin_ID: str = str(int(pattern.search(rdiu).group()))

        match = re.search(r'\d+$', rdiu)
        idx = match.group() if match else '0'
        unit.Config_Pin_ID: str = str(int(idx))
        unit.Unit_ID: str = str(int(idx))
        unit.Unit_Name: str = rdiu
        unit_elem: etree._Element = etree.Element(
            Unit.__name__, unit.toOrderedDict())

        a825ports_elem: etree._Element = self._xcreate_a825ports(
            rdiu, riucls_fpath, canport_group)
        if len(x3(a825ports_elem).selectall(".//A825Port")) > 0:
            unit_elem.append(a825ports_elem)

        a429ports_elem: etree._Element = self._xcreate_a429ports(
            rdiu, riucls_fpath, a429port_group)
        if len(x3(a429ports_elem).selectall(".//A429Port")) > 0:
            unit_elem.append(a429ports_elem)

        rs422ports_elem: etree._Element = self._xcreate_rs422ports(
            rdiu, riucls_fpath, rs422port_group)
        if len(x3(rs422ports_elem).selectall(".//RS422Port")) > 0:
            unit_elem.append(rs422ports_elem)

        return unit_elem

    @staticmethod
    def _xcreate_a429ports(rdiu: str, riucls_fpath: str, a429port_group: x3_group) -> etree._Element:
        a429ports_elem: etree._Element = etree.Element(
            A429Ports.__name__, A429Ports().toOrderedDict())
        pattern = re.compile(r"([0-9]+)$")

        port_rx_id: int = 1000
        port_tx_id: int = 1100
        for a429physport in a429port_group:
            guiddef: str = a429physport.attrib("GuidDef")
            a429portcls: x3 = x3(xmlelempuller.get(riucls_fpath, guiddef))

            a429port: A429Port = A429Port()
                
            no_suffix = 0
            a429physport_suffix = a429physport.attrib("Name").split("_")[-1]
            if a429physport_suffix.isdigit():
                port_id_suffix = int(a429physport_suffix)
            else:
                no_suffix = 1

            if a429portcls.attrib("Direction") == "Source":
                a429port.Tx_Rx: str = "Tx"
                if no_suffix == 1:
                    port_tx_id += 1
                    a429port.Port_ID: str = str(port_tx_id)
                else:
                    a429port.Port_ID: str = str(port_tx_id + port_id_suffix)
            else:                  
                a429port.Tx_Rx: str = "Rx"
                if no_suffix == 1:
                    port_rx_id += 1
                    a429port.Port_ID: str = str(port_rx_id)
                else:
                    a429port.Port_ID: str = str(port_rx_id + port_id_suffix)
            a429port.Port_Name: str = rdiu + '.' + a429physport.attrib("Name")

            a429port.Template_Inst_ID: str = a429physport.attrib(
                "TemplateInstance", "NA")
            a429port.Template_ID: str = a429physport.attrib(
                "Notes", a429portcls.attrib("Notes", UD))
            if a429port.Template_ID == UD:
                a429port.Template_ID = "40010"
            else:
                match = re.search(r'\d+$',  a429port.Template_ID)
                idx = match.group() if match else ''
                a429port.Template_ID = str(idx)

            # a429port.Bit_Rate = a429portcls.attrib("BitRate")
            BitRate = a429portcls.attrib("BitRate")
            if BitRate == "12.5kbps":
                a429port.Bit_Rate = "LOW"
            elif BitRate == "100kbps":
                a429port.Bit_Rate = "HIGH"
            else:
                a429port.Bit_Rate = "HIGH"
                            
            a429port.Bus_Parity = a429portcls.attrib("Parity", "ODD")

            a429port_elem: etree._Element = etree.Element(
                A429Port.__name__, a429port.toOrderedDict())
            a429ports_elem.append(a429port_elem)
        #!for
        a429ports_elem.attrib["MaxNumber"] = str(len(a429port_group))
        a429ports_elem.attrib["NumberInUsed"] = str(len(a429port_group))
        return a429ports_elem


    @staticmethod
    def _xcreate_rs422ports(rdiu: str, riucls_fpath: str, rs422port_group: x3_group) -> etree._Element:
        rs422ports_elem: etree._Element = etree.Element(
            RS422Ports.__name__, RS422Ports().toOrderedDict())

        port_id: int = 3000
        for rs422physport in rs422port_group:
            guiddef: str = rs422physport.attrib("GuidDef")
            rs422portcls: x3 = x3(xmlelempuller.get(riucls_fpath, guiddef))

            rs422port = RS422Port()
            port_id += 1
            rs422port.Port_ID: str = str(port_id)
            rs422port.Port_Name: str = rdiu + '.' + rs422physport.attrib("Name")
            rs422port.Bit_Rate = re.findall('\d+',rs422portcls.attrib("BitRate"))[0]
            rs422port.Bus_Parity = rs422portcls.attrib("Parity")
            rs422port.Flow_Control = rs422portcls.attrib("Flow_Control")
            rs422port.Data_Bits = "8"
            rs422port.Stop_Bits = "1"
            rs422port.Template_Inst_ID: str = "-1"
            rs422port.Template_ID: str = "-1"

            rs422port_elem: etree._Element = etree.Element(
                RS422Port.__name__, rs422port.toOrderedDict())
            rs422ports_elem.append(rs422port_elem)
        #!for
        rs422ports_elem.attrib["MaxNumber"] = "20"
        rs422ports_elem.attrib["NumberInUsed"] = str(len(rs422port_group))
        return rs422ports_elem

  
    @staticmethod
    def _xcreate_a825ports(rdiu: str, riucls_fpath: str, canport_group: x3_group) -> etree._Element:
        a825ports_elem: etree._Element = etree.Element(
            A825Ports.__name__, A825Ports().toOrderedDict())
    
        port_rx_id: int = 2000
        port_tx_id: int = 2100
        for canphysport in canport_group:
            guiddef: str = canphysport.attrib("GuidDef")
            a825portcls: x3 = x3(xmlelempuller.get(riucls_fpath, guiddef))

            a825port: A825Port = A825Port()         
                
            if a825portcls.attrib("Direction") == "Source":
                a825port.Tx_Rx: str = "Tx"
                port_tx_id += 1
                a825port.Port_ID: str = str(port_tx_id)
            else:                  
                a825port.Tx_Rx: str = "Rx"
                port_rx_id += 1
                a825port.Port_ID: str = str(port_rx_id)
            a825port.Port_Name: str = rdiu + '.' + canphysport.attrib("Name")
          
            a825port.Template_Inst_ID: str = canphysport.attrib(
                "TemplateInstance", "NA")
            a825port.Template_ID: str = canphysport.attrib(
                "Notes", a825portcls.attrib("Notes", UD))
            if a825port.Template_ID == UD:
                a825port.Template_ID = "40010"
            else:
                match = re.search(r'\d+$',  a825port.Template_ID)
                idx = match.group() if match else ''
                a825port.Template_ID = str(idx)

            # Bit_Rate: 20K = LOW  100K = MED  500K = HIGH  500K = default
            bit_rate: str = "500K"
            if a825portcls.attrib("CANBitRate") == "HIGH":
                bit_rate = "500K"
            elif a825portcls.attrib("CANBitRate") == "MED":
                bit_rate = "100K"
            elif a825portcls.attrib("CANBitRate") == "LOW":
                bit_rate = "20K"
            a825port.Bit_Rate = bit_rate

            # Terminate_Res original in java says todo (2018-12-27 23:43:22)
            a825port.Termination_Res = "Yes" if canphysport.attrib(
                "RIUSignalRedundancy") != "0" else "No"

            a825port_elem: etree._Element = etree.Element(
                A825Port.__name__, a825port.toOrderedDict())
            a825ports_elem.append(a825port_elem)
        #!for
        a825ports_elem.attrib["MaxNumber"] = str(len(canport_group))
        a825ports_elem.attrib["NumberInUsed"] = str(len(canport_group))
        return a825ports_elem

    @staticmethod
    def _xcreate_analog_unit(rdiu: str, riu_fpath: str, riucls_fpath: str) -> etree._Element:
        riu_root = xmlpuller.get(riu_fpath).getroot()
        analogphysport_group: x3 = x3(riu_root).selectall("AnalogPhysPort").filter(lambda x:  x3(
                xmlelempuller.get(riucls_fpath, x.attrib("GuidDef"))).attrib("AnalogPortType")!="Discrete")
        disphysport_group: x3 = x3(riu_root).selectall("AnalogPhysPort").filter(lambda x:  x3(
                xmlelempuller.get(riucls_fpath, x.attrib("GuidDef"))).attrib("AnalogPortType")=="Discrete")
        # pattern = re.compile(r"([0-9]+)$")
        unit = Unit()
        # unit.Config_Pin_ID: str = str(int(pattern.search(rdiu).group()))

        match = re.search(r'\d+$', rdiu)
        idx = match.group() if match else '0'
        unit.Config_Pin_ID: str = str(int(idx))
        unit.Unit_ID: str = str(int(idx))
        unit.Unit_Name: str = rdiu
        unit_elem: etree._Element = etree.Element(
            Unit.__name__, unit.toOrderedDict())
        analogports_elem: etree._Element = etree.Element(
            AnalogPorts.__name__, AnalogPorts().toOrderedDict())
        disports_elem: etree._Element = etree.Element(
            DISCPorts.__name__, DISCPorts().toOrderedDict())

        analog_rx_id: int = 6000
        analog_tx_id: int = 6100
        dis_rx_id: int = 5000
        dis_tx_id: int = 5100

        #Crate Analogports
        for analogphysport in analogphysport_group:
            guiddef: str = analogphysport.attrib("GuidDef")
            analogphysportcls: x3 = x3(
                xmlelempuller.get(riucls_fpath, guiddef))

            analogport: AnalogPort = AnalogPort()

            if analogphysportcls.attrib("Direction") == "Source":
                analogport.Tx_Rx: str = "Tx"
                analog_tx_id += 1
                analogport.Port_ID: str = str(analog_tx_id)
            else:                  
                analogport.Tx_Rx: str = "Rx"
                analog_rx_id += 1
                analogport.Port_ID: str = str(analog_rx_id)
            analogport.Port_Name: str = rdiu + \
                '.' + analogphysport.attrib("Name")
                
            analogport.Template_Inst_ID: str = analogphysport.attrib(
                "TemplateInstance", "40010_A01")
            analogport.Template_ID: str = analogphysport.attrib(
                "Notes", analogphysportcls.attrib("Notes", UD))
            if analogport.Template_ID == UD:
                analogport.Template_ID = "40010"
            else:
                match = re.search(r'\d+$',  analogport.Template_ID)
                idx = match.group() if match else ''
                analogport.Template_ID = str(idx)
            analogport_elem: etree._Element = etree.Element(
                AnalogPort.__name__, analogport.toOrderedDict())
            analogports_elem.append(analogport_elem)
        # !for
        analogports_elem.attrib["MaxNumber"] = str(len(analogphysport_group))
        analogports_elem.attrib["NumberInUsed"] = str(
            len(analogphysport_group))

        if len(analogphysport_group) > 0:
            unit_elem.append(analogports_elem)

        #Crate DISports
        for analogphysport in disphysport_group:
            guiddef: str = analogphysport.attrib("GuidDef")
            analogphysportcls: x3 = x3(
                xmlelempuller.get(riucls_fpath, guiddef))

            analogport: DISCPort = DISCPort()
            if analogphysportcls.attrib("Direction") == "Source":
                analogport.Tx_Rx: str = "Tx"
                dis_tx_id += 1
                analogport.Port_ID: str = str(dis_tx_id)
            else:                  
                analogport.Tx_Rx: str = "Rx"
                dis_rx_id += 1
                analogport.Port_ID: str = str(dis_rx_id)
            analogport.Port_Name: str = rdiu + \
                '.' + analogphysport.attrib("Name")
                
            analogport.Template_Inst_ID: str = analogphysport.attrib(
                "TemplateInstance", "40010_A01")
            analogport.Template_ID: str = analogphysport.attrib(
                "Notes", analogphysportcls.attrib("Notes", UD))
            if analogport.Template_ID == UD:
                analogport.Template_ID = "40010"
            else:
                match = re.search(r'\d+$',  analogport.Template_ID)
                idx = match.group() if match else ''
                analogport.Template_ID = str(idx)
            analogport_elem: etree._Element = etree.Element(
                "DISCPort", analogport.toOrderedDict())
            disports_elem.append(analogport_elem)
        # !for
        disports_elem.attrib["MaxNumber"] = str(len(disphysport_group))
        disports_elem.attrib["NumberInUsed"] = str(
            len(disphysport_group))

        if len(disphysport_group) > 0:
            unit_elem.append(disports_elem)

        return unit_elem
