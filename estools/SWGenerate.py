from lxml import etree
from .log import logger
from typing import Dict, List, Tuple
from x3 import x3, xml2file
import uuid
import re
from .CalculateMulticastIP import UD, samplingPorts, queuingPorts, calculate_multicast_ipaddress
from common.operation import recursive_parent

class SwitchBuilder:
    def __init__(self, root, filepath, partitionInfo, guidPorts: Dict[str, Tuple[x3, x3]], hardware, sendInfo, recvInfo, toporoot):
        self._xmlroot = x3(root)
        self._filepath = filepath
        self._partitionInfo: List[x3] = partitionInfo
        self._guidPorts = guidPorts
        self._hardware = hardware
        self._sendInfo: List[Tuple[x3, x3]] = sendInfo
        self._recvInfo: List[Tuple[x3, x3]] = recvInfo
        self._portsTuples: List[Tuple[x3, x3]] = []
        self._portsTuples.extend(sendInfo)
        self._portsTuples.extend(recvInfo)
        self._toporoot = toporoot

    def buildAll(self):
        self.buildHeader()
        self.buildEndsystem()
        self.buildVLs()
        self.buildBindings()
        self.buildApplicationPorts()
        xml2file(self._xmlroot._elem, self._filepath)

    def buildHeader(self):
        self._xmlroot._elem.set("ESLoadPN", "ABC")
        self._xmlroot._elem.set("InputCRC32", "244D14E3")
        self._xmlroot._elem.set("XsdVersion", "1002545-002")

    def buildEndsystem(self):
        applications = list(filter(lambda x: x.tag == "Application", self._partitionInfo))
        if len(applications) != 1:
            logger.error("{0} has more than one application".format(self._hardware))
            return
        EndSystem = etree.Element("EndSystem")
        EndSystem.set("ExtGuid", "123")
        EndSystem.set("Guid", str(uuid.uuid4()))
        EndSystem.set("IpAddress", applications[0].attrib("IpAddress"))
        EndSystem.set("Name", self._hardware)
        EndSystem.set("SchedulingModel", "No Contention")
        AesPhysPort = etree.Element("AesPhysPort")
        AesPhysPort.set("ExtGuid", "123")
        AesPhysPort.set("Guid", str(uuid.uuid4()))
        AesPhysPort.set("Medium", "COPPER")
        AesPhysPort.set("Name", "INTERNAL")
        AesPhysPort.set("Speed", "100")
        EndSystem.append(AesPhysPort)
        self._xmlroot._elem.append(EndSystem)

    def buildApplicationPorts(self):
        ApplicationPorts = etree.Element("ApplicationPorts")
        for portref, icdport in self._portsTuples:
            if -1 != portref.attrib('Name').find('ATE_MIB_REQUEST_RX'):
                continue
            if -1 != portref.attrib('Name').find('ICMP_ECHO_REQUEST_RX'):
                continue
            if -1 != portref.attrib('Name').find('ICMP_ECHO_RESPONSE_TX'):
                continue
            if -1 != portref.attrib('Name').find('ATE_MIB_RESPONSE_TX'):
                continue
            ApplicationPort = etree.Element("ApplicationPort")
            if icdport.attrib("Direction") == "Source":
                ApplicationPort.set("ApplicationPortDirection", "Transmit")
            elif icdport.attrib("Direction") == "Destination":
                ApplicationPort.set("ApplicationPortDirection", "Receive")
            else:
                logger.error("Direction error in {0}: {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            # !if
            if "-1" == icdport.attrib("MessageSize"):
                support_porttags = frozenset(["HFQueuingPort", "HFSamplingPort", "A653SamplingPort", "A653QueuingPort"])
                icdsendport = recursive_parent(icdport.parent(), tags=support_porttags)
                ApplicationPort.set("ApplicationPortMessageSize", icdsendport.attrib("MessageSize"))
            else:
                ApplicationPort.set("ApplicationPortMessageSize", icdport.attrib("MessageSize"))
            #Y12 SW special Processing
            ApplicationPort.set("ApplicationPortName", re.sub("_Port", "", icdport.attrib("Name")))
            if ApplicationPort.get("ApplicationPortName") == "SWITCH_HM_CMD_RESPONSE_TX":
                ApplicationPort.set("ApplicationPortName", "SWITCH_HM_COMMAND_RESPONSE_TX")
            
            ApplicationPort.set("ApplicationPortQueueDepth", icdport.attrib("QueueLength", "1"))
            if icdport.tag in samplingPorts:
                ApplicationPort.set("ApplicationPortType", "Sampling")
            elif icdport.tag in queuingPorts:
                ApplicationPort.set("ApplicationPortType", "Queuing")
            else:
                logger.error("tag error in {}: {}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            ApplicationPort.set("COMPortID", portref.parent().attrib("ID"))
            ApplicationPort.set("ExtGuid", "123")
            ApplicationPort.set("Guid", portref.attrib("Guid"))
            ApplicationPorts.append(ApplicationPort)
        # !for
        self._xmlroot._elem.append(ApplicationPorts)

    def buildVLs(self):
        VLs = etree.Element("VLs")
        vlFlagTx = "0"
        lastVLTx = 0
        vlFlagRx = "0"
        lastVLRx = 0
        for portref, icdport in self._sendInfo:
            virtualLink = portref.parent().parent()
            if virtualLink.attrib("ID") != vlFlagTx:
                TxVL = etree.Element("TxVL")
            else:
                TxVL = lastVLTx
            SrcComPort = etree.Element("SrcComPort")
            # TxVL.set("BAG", virtualLink.attrib("BAG"))
            TxVL.set("BAG", "128")
            TxVL.set("ExtGuid", "123")
            TxVL.set("Guid", virtualLink.attrib("Guid"))
            TxVL.set("HighIntegrity", "False")
            TxVL.set("MaxFrameSize", virtualLink.attrib("MTU"))
            TxVL.set("MinFrameSize", "64")
            TxVL.set("Name", virtualLink.attrib("Name"))
            # BUG 已修复，从Topoinfo.xml 取网络号，此规则之应用于交换机。终端不变，还是从VL里取, RxVL类似
            txhardware = icdport.parent().attrib("Hardware")
            switchnodes = [switch for switch in self._toporoot.selectall(".//Switches/Switch") if switch.attrib("Name") == txhardware]
            if 0 == len(switchnodes):
                raise Exception("can't find hardware {} in topoinfo.xml".format(txhardware))
            if len(switchnodes) > 1:
                raise Exception("more than one hardware {} in topoinfo.xml".format(txhardware))
            switchnode = switchnodes[0]
            TxVL.set("NetworkInterface", switchnode.attrib("Network"))
            # ----------------------------------------------------------------------------------------
            TxVL.set("VLID", virtualLink.attrib("ID"))
            # SrcComPort.set("DestTransportID", portref.parent().attrib("UdpSrcId"))
            SrcComPort.set("Guid", portref.attrib("Guid"))
            SrcComPort.set("HighIntegrityMethod", "None")
            comportTx = portref.parent()
            comportRxs = [TxPort_Ref.parent() for TxPort_Ref in virtualLink.selectall('.//ComPortRx/TxPort_Ref') if TxPort_Ref.attrib('Guid') == comportTx.attrib('Guid')]
            rxPortRefs = [portRef for comportRx in comportRxs for portRef in comportRx.selectall('.//Port_Ref')]
            SrcComPort.set("DestTransportID", rxPortRefs[0].parent().attrib("UdpDstId"))
            if portref.parent().attrib('IPDestAddrFormat') == 'MULTICAST':
                SrcComPort.set("IpDestAddress", calculate_multicast_ipaddress(virtualLink.attrib('ID')))
            elif portref.parent().attrib('IPDestAddrFormat') == 'UNICAST':
                if len(rxPortRefs) == 1 and self._guidPorts.get(rxPortRefs[0].attrib('Guid')) and self._guidPorts.get(rxPortRefs[0].attrib('Guid'))[0][1].attrib("IpAddress"):
                    SrcComPort.set("IpDestAddress", self._guidPorts.get(rxPortRefs[0].attrib('Guid'))[0][1].attrib('IpAddress'))
                else:
                    logger.error("generate ipaddress error")
                    SrcComPort.set("IpDestAddress", UD)
                # !if
            else:
                logger.error("IPDestAddrFormat in VirtualLinks.xml at {} error!".format(comportTx._elem.sourceline))
                SrcComPort.set("IpDestAddress", UD)
            SrcComPort.set("IpDestAddressMethod", "SAP" if -1 != portref.attrib("Name").find("ICMP_ECHO_RESPONSE_TX") or -1 != portref.attrib("Name").find("ATE_MIB_RESPONSE_TX") else 'Static')
            SrcComPort.set("MaxMessageSize", icdport.attrib("MessageSize"))
            SrcComPort.set("MessagePeriod", "9")
            if icdport.tag in samplingPorts:
                SrcComPort.set("PortType", "Sampling")
            elif icdport.tag in queuingPorts:
                SrcComPort.set("PortType", "Queuing")
            else:
                logger.error("tag error in {}: {}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            SrcComPort.set("QueueDepth", icdport.attrib("QueueLength", "1"))
            SrcComPort.set("SourcePartitionID", "0")
            SrcComPort.set("SrcComPortID", portref.parent().attrib('ID'))
            SrcComPort.set("SrcTransportID", portref.parent().attrib('UdpSrcId'))
            SrcComPort.set("SubVLID", portref.parent().attrib('SubVLID'))
            SrcComPort.set("TransportProtocol", "1" if -1 != portref.attrib("Name").find("ICMP_ECHO_RESPONSE_TX") or -1 != portref.attrib("Name").find("ICMP_ECHO_REQUEST_RX") else '17')
            TxVL.append(SrcComPort)
            VLs.append(TxVL)
            vlFlagTx = virtualLink.attrib("ID")
            lastVLTx = TxVL
        for portref, icdport in self._recvInfo:
            virtuallink = portref.parent().parent()
            if virtuallink.attrib("ID") != vlFlagRx:
                Rxvl = etree.Element("RxVL")
            else:
                Rxvl = lastVLRx
            Rxvl.set("ExtGuid", "123")
            Rxvl.set("Guid", virtuallink.attrib('Guid'))
            Rxvl.set("HighIntegrity", "False")
            Rxvl.set("MaxFrameSize", virtuallink.attrib('MTU'))
            Rxvl.set("MinFrameSize", "64")
            Rxvl.set("Name", virtuallink.attrib('Name'))
            # BUG 已修复，从Topoinfo.xml 取网络号，此规则之应用于交换机。终端不变，还是从VL里取
            rxhardware = icdport.attrib("Hardware")
            switchnodes = [switch for switch in self._toporoot.selectall(".//Switches/Switch") if switch.attrib("Name") == rxhardware]
            if 0 == len(switchnodes):
                raise Exception("can't find hardware {} in topoinfo.xml".format(rxhardware))
            if len(switchnodes) > 1:
                raise Exception("more than one hardware {} in topoinfo.xml".format(rxhardware))
            switchnode = switchnodes[0]
            Rxvl.set("NetworkInterface", switchnode.attrib("Network"))
            # ------------------------------------------------------------------------------
            srcportrefs = [cptx.select(".//Port_Ref") for cptx in virtuallink.selectall(".//ComPortTx") if cptx.attrib("Guid") == portref.parent().select(".//TxPort_Ref").attrib("Guid")]
            if len(srcportrefs) != 1:
                logger.error("get comporttx from comportrx error, {0}: [0}".format(portref._elem.base, portref._elem.sourceline))
                continue
            srcportref = srcportrefs[0]
            if not self._guidPorts.get(srcportref.attrib("Guid")):
                logger.error("{0} is not exist, impossible!".format(srcportref.attrib("Guid")))
                continue
            txport = self._guidPorts[srcportref.attrib("Guid")][0][1]
            hardware = txport.parent().attrib("Hardware") if txport.parent().tag == "Application" else txport.attrib("Hardware")
            network = "B" if portref.parent().attrib("Network") == "B" else "A"
            endsystems = [endsystem for endsystem in self._toporoot.selectall(".//EndSystem") if endsystem.attrib("Name") == hardware]
            if len(endsystems) != 1:
                logger.error("generate macaddress error!")
                continue
            aesports = endsystems[0].selectall(".//AesPhysPort")
            macs = [aesport.attrib("MACAddress") for aesport in aesports if aesport.attrib("Network") == network or endsystems[0].attrib("HwType") in ["ACS", "ARS"]]
            if len(macs) != 1:
                logger.error("generate macaddress error!")
                continue
            Rxvl.set("SrcMACAddress", macs[0])
            Rxvl.set("SrcMACValidationEnabled", "False")
            Rxvl.set("VLID", virtuallink.attrib('ID'))
            DestComPort = etree.Element("DestComPort")
            DestComPort.set("DestComPortID", portref.parent().attrib('ID'))
            DestComPort.set("DestTransportID", portref.parent().attrib('UdpDstId'))
            DestComPort.set("ExtGuid", "123")
            DestComPort.set("Guid", portref.attrib('Guid'))
            DestComPort.set("HighIntegrityMethod", "None")

            txPortRefs = [txPortRef for txPortRef in virtuallink.selectall(".//ComPortTx/Port_Ref") if txPortRef.parent().attrib("Guid") == portref.parent().select(".//TxPort_Ref").attrib("Guid")]
            if len(txPortRefs) != 1:
                logger.error("Get ComPortTx from TxPort_Ref error, sourceline: {0}".format(portref._elem.sourceline))
                continue
            txPortRef = txPortRefs[0]
            # DestComPort.set("DestTransportID", txPortRef.parent().attrib("UdpSrcId"))
            if txPortRef.parent().attrib("IPDestAddrFormat") == "UNICAST":
                DestComPort.set("IpDestAddress", icdport.attrib('IpAddress', UD))
            elif txPortRef.parent().attrib("IPDestAddrFormat") == "MULTICAST":
                DestComPort.set("IpDestAddress", calculate_multicast_ipaddress(virtuallink.attrib('ID')))
            else:
                logger.error("IPDestAddrFormat in VirtualLinks.xml at {} error!".format(txPortRef.parent()._elem.sourceline))
                DestComPort.set("IpDestAddress", UD)
            if "-1" == icdport.attrib("MessageSize"):
                support_porttags = frozenset(["HFQueuingPort", "HFSamplingPort", "A653SamplingPort", "A653QueuingPort"])
                icdsendport = recursive_parent(icdport.parent(), tags=support_porttags)
                DestComPort.set("MaxMessageSize", icdsendport.attrib("MessageSize"))
            else:
                DestComPort.set("MaxMessageSize", icdport.attrib("MessageSize"))
            DestComPort.set("MessagePeriod", "6")
            # if icdport.attrib("Networks") == "Both":
            #     DestComPort.set("NetworkID", "A")
            # else:
            #     DestComPort.set("NetworkID", icdport.attrib("Networks"))
            DestComPort.set("NetworkID", icdport.attrib("Networks"))    # glzhu modify, 2020-4-2, Networks of SW-ES should be A or B
            if icdport.tag in samplingPorts:
                DestComPort.set("PortType", "Sampling")
            elif icdport.tag in queuingPorts:
                DestComPort.set("PortType", "Queuing")
            else:
                logger.error("tag error in {}: {}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            DestComPort.set("QueueDepth", icdport.attrib("QueueLength", "1"))
            DestComPort.set("TransportProtocol", "1" if -1 != portref.attrib("Name").find("ICMP_ECHO_RESPONSE_TX") or -1 != portref.attrib("Name").find("ICMP_ECHO_REQUEST_RX") else "17")
            Rxvl.append(DestComPort)
            VLs.append(Rxvl)
            vlFlagRx = virtuallink.attrib("ID")
            lastVLRx = Rxvl
        self._xmlroot._elem.append(VLs)

    def buildBindings(self):
        icmpbindings = etree.Element('ICMPBindings')
        snmpbindings = etree.Element('SNMPBindings')
        icmp_portpair = etree.Element('PortPair')
        snmp_portpair = etree.Element('PortPair')
        for portref, icdport in self._portsTuples:
            if -1 != portref.attrib('Name').find('ICMP_ECHO_REQUEST_RX'):
                icmp_portpair.set('DestComPortID', portref.parent().attrib('ID'))
            # endif
            if -1 != portref.attrib('Name').find('ICMP_ECHO_RESPONSE_TX'):
                icmp_portpair.set('SrcComPortID', portref.parent().attrib('ID'))
            # endif
            if -1 != portref.attrib('Name').find('ATE_MIB_REQUEST_RX'):
                snmp_portpair.set('DestComPortID', portref.parent().attrib('ID'))
            # endif
            if -1 != portref.attrib('Name').find('ATE_MIB_RESPONSE_TX'):
                snmp_portpair.set('SrcComPortID', portref.parent().attrib('ID'))
            # endif
        icmpbindings.append(icmp_portpair)
        snmpbindings.append(snmp_portpair)
        self._xmlroot._elem.append(icmpbindings)
        self._xmlroot._elem.append(snmpbindings)