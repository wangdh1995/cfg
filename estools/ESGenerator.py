import os
from lxml import etree
from .log import logger
from typing import Dict, List, Tuple
from itertools import groupby
from x3 import x3, xml2file
from .CalculateMulticastIP import UD, samplingPorts, queuingPorts, calculate_multicast_ipaddress
import time
from common.operation import recursive_parent
# from .txt2file import txt2file

class ESBuilder:
    def __init__(self, root, filepath, partitionInfo, guidPorts: Dict[str, Tuple[x3, x3]], hardware, sendInfo, recvInfo, vlroot, toporoot, locationID=""):
        self._xmlroot = x3(root)
        self._partitionInfo: List[x3] = partitionInfo
        self._guidPorts = guidPorts
        self._hardware = hardware
        self.locationID = locationID
        self._sendInfo: List[Tuple[x3, x3]] = sendInfo
        self._recvInfo = recvInfo
        self._filepath = filepath
        self._vlroot = vlroot
        self._toporoot=toporoot


    def buildAll(self):
        self.buildHeader()
        self.buildPartitions()
        self.buildSendports()
        self.buildRecvports()
        self.buildSendVL()
        self.buildRecVL()
        xml2file(self._xmlroot._elem, self._filepath)
        print(self._filepath)

        # txtpath = os.path.join(os.path.dirname(self._filepath), self._hardware + '.txt')
        # print(txtpath)
        # txt2file(self._hardware, self._xmlroot, txtpath, self._vlroot, self._recvInfo, self._toporoot)

    def buildHeader(self):
        self._xmlroot._elem.set("CfgFileNo", "1")
        self._xmlroot._elem.set("CfgTableCount", "4")
        self._xmlroot._elem.set("Date", time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) ))
        self._xmlroot._elem.set("SWPartNum", "ACT4A-DY20-0003")
        self._xmlroot._elem.set("Version", self._toporoot.attrib("ICDVerison") or "")
        EndSystemTable = etree.Element("EndSystemTable")
        EndSystemTable.set("Arinc615A", "1")
        EndSystemTable.set("DomainID", "1")
        EndSystemTable.set("IcmpMode", "0")
        EndSystemTable.set("LocationID", self.locationID)
        EndSystemTable.set("Name", self._hardware)
        EndSystemTable.set("PortSpeed", "100")
        EndSystemTable.set("SideID", "2")
        EndSystemTable.set("SnmpMode", "1")
        self._xmlroot._elem.append(EndSystemTable)


    def buildPartitions(self):
        nameset = set()
        for partition in self._partitionInfo:
            PartitionItem = etree.Element("PartitionItem")
            if partition.tag == "Application":
                if partition.attrib("Name") in nameset:
                    continue
                PartitionItem.set("Name", partition.attrib("Name"))
                PartitionItem.set("PartitionID", partition.attrib("PartitionId"))
                PartitionItem.set("IPAddress", partition.attrib("IpAddress"))
                nameset.add(partition.attrib("Name"))
            else:
                if partition.attrib("PartitionName") in nameset:
                    continue
                PartitionItem.set("Name", partition.attrib("PartitionName"))
                PartitionItem.set("PartitionID", partition.attrib("PartitionId"))
                PartitionItem.set("IPAddress", partition.attrib("IpAddress",""))
                nameset.add(partition.attrib("PartitionName"))
            self._xmlroot.select('.//EndSystemTable')._elem.append(PartitionItem)


    def buildSendports(self):
        if not self._sendInfo:
            return
        for txPortRef, icdPort in self._sendInfo:
            sendport = etree.Element("SendPort")
            virtualLink = txPortRef.parent().parent()
            comportTx = txPortRef.parent()
            comportRxs = [TxPort_Ref.parent() for TxPort_Ref in virtualLink.selectall('.//ComPortRx/TxPort_Ref') if TxPort_Ref.attrib('Guid') == comportTx.attrib('Guid')]
            rxPortRefs = [portRef for comportRx in comportRxs for portRef in comportRx.selectall('.//Port_Ref')]
            sendport.set("BufferNum", icdPort.attrib('QueueLength', '1'))
            if txPortRef.parent().attrib('IPDestAddrFormat') == 'MULTICAST':
                sendport.set("DstIP", calculate_multicast_ipaddress(virtualLink.attrib('ID')))
            elif txPortRef.parent().attrib('IPDestAddrFormat') == 'UNICAST':
                if len(rxPortRefs) == 1 and self._guidPorts.get(rxPortRefs[0].attrib('Guid')) and self._guidPorts.get(rxPortRefs[0].attrib('Guid'))[0][1].attrib("IpAddress"):
                    sendport.set("DstIP", self._guidPorts.get(rxPortRefs[0].attrib('Guid'))[0][1].attrib('IpAddress'))
                else:
                    logger.error("generate ipaddress error")
                    sendport.set("DstIP", UD)
                # !if
            else:
                logger.error("IPDestAddrFormat in VirtualLinks.xml at {} error!".format(comportTx._elem.sourceline))
                sendport.set("DstIP", UD)
            # !if
            if len(rxPortRefs) < 1:
                logger.error("ComPortTx does have correspond ComPortRx, lineno: {}".format(comportTx._elem.sourceline))
            else:
                sendport.set("DstUDP", rxPortRefs[0].parent().attrib('UdpDstId'))
            # !if
            try:
                message = int(icdPort.attrib("MessageSize"))
                mtu = int(virtualLink.attrib("MTU"))
            except:
                logger.log("cannot convert MessageSize or MTU to int, {0}: {1}, {2}: {3}".format(icdPort._elem.base, icdPort._elem.sourceline, virtualLink._elem.base, virtualLink._elem.sourceline))
                continue
            sendport.set("FragmentationAllowed", "1" if message > mtu else "0")
            sendport.set("LoaderID", "0")
            sendport.set("MessageLength", icdPort.attrib("MessageSize"))
            sendport.set("PartitionId", icdPort.parent().attrib("PartitionId"))
            sendport.set("PortId", txPortRef.parent().attrib("ID"))
            if icdPort.tag in samplingPorts:
                sendport.set("PortType", "0" )
            elif icdPort.tag in queuingPorts:
                sendport.set("PortType", "1")
            else:
                logger.error("icdPort tag {0} error, file: {1} lineno: {2}".format(icdPort.tag, icdPort._elem.base, icdPort._elem.sourceline))
                continue
            # !if
            sendport.set("SamplingFrequency", icdPort.attrib('SamplePeriod') or icdPort.attrib('RefreshPeriod'))
            sendport.set("ServiceType", "0")
            sendport.set("SnmpID", "0")
            sendport.set("SrcUDP", comportTx.attrib('UdpSrcId'))
            sendport.set("TxSubvlId", comportTx.attrib('SubVLID'))
            sendport.set("TxVlId", virtualLink.attrib('ID'))
            self._xmlroot.select('.//EndSystemTable')._elem.append(sendport)
        # !for

    def buildRecvports(self):
        if not self._recvInfo:
            return
        PortIdSet = set()       # glzhu add, 2020-11-18, fix duplicated PortId bug, especially when use incremental mode
        for rxPortRef, icdPort in self._recvInfo:
            recvport = etree.Element("ReceivePort")
            comPortRx = rxPortRef.parent()
            PortId = comPortRx.attrib("ID")
            if PortId in PortIdSet:
                continue
            else:
                PortIdSet.add(PortId)
            virtualLink = comPortRx.parent()
            txPortRefs = [txPortRef for txPortRef in virtualLink.selectall(".//ComPortTx/Port_Ref") if txPortRef.parent().attrib("Guid") == comPortRx.select(".//TxPort_Ref").attrib("Guid")]
            if len(txPortRefs) != 1:
                logger.error("Get ComPortTx from TxPort_Ref error, sourceline: {0}".format(rxPortRef._elem.sourceline))
                continue
            txPortRef = txPortRefs[0]
            if self._guidPorts.get(txPortRef.attrib("Guid")):
                icdTxPort = self._guidPorts[txPortRef.attrib("Guid")][0][1]
            else:
                logger.error("Get Appinfo Port error, Guid: {}".format(txPortRef.attrib("Guid")))
                continue
            recvport.set("BufferNum", icdPort.attrib('QueueLength', '1'))
            if txPortRef.parent().attrib("IPDestAddrFormat") == "UNICAST":
                recvport.set("DstIP", icdPort.attrib('IpAddress', UD))
            elif txPortRef.parent().attrib("IPDestAddrFormat") == "MULTICAST":
                recvport.set("DstIP", calculate_multicast_ipaddress(virtualLink.attrib('ID')))
            else:
                logger.error("IPDestAddrFormat in VirtualLinks.xml at {} error!".format(txPortRef.parent()._elem.sourceline))
                recvport.set("DstIP", UD)
            recvport.set("DstUDP", comPortRx.attrib("UdpDstId", UD))
            if "-1" == icdPort.attrib("MessageSize"):
                support_porttags = frozenset(["HFQueuingPort", "HFSamplingPort", "A653SamplingPort", "A653QueuingPort"])
                icdsendport = recursive_parent(icdPort.parent(), tags=support_porttags)
                recvport.set("MessageLength", icdsendport.attrib("MessageSize"))
                msgSize = int(icdsendport.attrib("MessageSize"))
            else:
                recvport.set("MessageLength", icdPort.attrib("MessageSize","500"))
                msgSize = int(icdPort.attrib("MessageSize","500"))
            try:
                mtu = int(virtualLink.attrib("MTU"))
            except:
                logger.log("cannot convert MessageSize or MTU to int, {0}: {1}, {2}: {3}".format(icdPort._elem.base, icdPort._elem.sourceline, virtualLink._elem.base, virtualLink._elem.sourceline))
                continue
            recvport.set("FragmentationAllowed", "1" if msgSize > mtu else "0")
            recvport.set("LoaderID", "0")            
            recvport.set("PortId", PortId)
            if icdPort.tag in samplingPorts:
                recvport.set("PortType", "0" )
            elif icdPort.tag in queuingPorts:
                recvport.set("PortType", "1")
            else:
                logger.error("icdPort tag {0} error, file: {1} lineno: {2}".format(icdPort.tag, icdPort._elem.base, icdPort._elem.sourceline))
                continue
            # !if
            recvport.set("RxVlId", virtualLink.attrib("ID"))
            recvport.set("SamplingFrequency", icdPort.attrib('SamplePeriod') or icdPort.attrib('RefreshPeriod'))
            recvport.set("ServiceType", "0")
            recvport.set("SnmpID", "0")
            recvport.set("SrcIP", icdTxPort.parent().attrib("IpAddress"))
            recvport.set("SrcUDP", txPortRef.parent().attrib("UdpSrcId"))
            self._xmlroot.select(".//EndSystemTable")._elem.append(recvport)
        # !for

    def buildSendVL(self):
        if not self._sendInfo:
            logger.info("{0} does not hava sendport".format(self._hardware))
            return
        for key, generator in groupby(sorted(self._sendInfo, key=lambda x: x[0].parent().parent().attrib('ID')), lambda x: x[0].parent().parent().attrib('ID')):
            sendvl = etree.Element("ES_SndVL")
            dstEsNames = set()
            icdidset = set()
            info = list(generator)
            if len(info) < 1:
                logger.error("it is impossible here!")
            for txPortRef, icdport in info:
                virtualLink = txPortRef.parent().parent()
                comportRxs = [tport.parent() for tport in virtualLink.selectall(".//ComPortRx/TxPort_Ref") if tport.attrib("Guid") == txPortRef.parent().attrib("Guid")]
                for comportRx in comportRxs:
                    for rxportref in comportRx.selectall(".//Port_Ref"):
                        if self._guidPorts.get(rxportref.attrib("Guid")):
                            dstEsNames.add(self._guidPorts[rxportref.attrib("Guid")][0][1].attrib("Hardware"))
                        # !if
                    # !for
                # !for
                icdidset.add(txPortRef.parent().attrib("ID"))
            # !for
            for dstesname in dstEsNames:
                dstesnamelist = etree.Element("DstESNameList")
                dstesnamelist.set("DstESName", dstesname)
                sendvl.append(dstesnamelist)
            for icdid in icdidset:
                icditem = etree.Element("ICDItem")
                icditem.set("ICDID", icdid)
                sendvl.append(icditem)
            try:
                bag = str(int(float(virtualLink.attrib('BAG'))))
            except ValueError:
                logger.error("virtualLink BAG value error in line: {}".format(virtualLink._elem.sourceline))
                bag = UD
            sendvl.set("BAG", bag)
            sendvl.set("Jitter", virtualLink.attrib('AesJitter'))
            sendvl.set("Lmax", virtualLink.attrib('MTU'))
            sendvl.set("Lmin", "64")

            if virtualLink.attrib("Networks") == "A":
                sendvl.set("NetSelect", "1")
            elif virtualLink.attrib("Networks") == "B":
                sendvl.set("NetSelect", "2")
            elif virtualLink.attrib("Networks") == "Both":
                sendvl.set("NetSelect", "3")
            else:
                logger.error("VirtualLink networks error: {0}".format(virtualLink.attrib("Networks") ))
                continue
            sendvl.set("Redundancy", "1")
            sendvl.set("RtcPeriod", "1000")
            sendvl.set("SWPort", "0")
            try:
                SamplingFrenquencyG = (int(infoItem[1].attrib('SamplePeriod') or infoItem[1].attrib('RefreshPeriod')) for infoItem in info)
                sendvl.set("SamplingFrequency", str(min(SamplingFrenquencyG)))
            except ValueError:
                logger.info("generate SamplingFrequency error, cannot change SamplePeriod or RefreshPeriod to int!".format(self._hardware))
            sendvl.set("ServiceType", "0")
            sendvl.set("SubvlCount", str(len(virtualLink.selectall('.//SubVL'))))
            sendvl.set("VLID", virtualLink.attrib('ID'))

            self._xmlroot.select(".//EndSystemTable")._elem.append(sendvl)
        # !for

    def buildRecVL(self):
        if not self._recvInfo:
            logger.info("{0} does not hava recvport".format(self._hardware))
            return
        recvlGenerator = groupby(sorted(self._recvInfo, key=lambda x: x[0].parent().parent().attrib("ID")), lambda x: x[0].parent().parent().attrib("ID"))
        for key, virtualLinkGenerator in recvlGenerator:
            virtualLinks = list(virtualLinkGenerator)
            recvlElem = etree.Element("ES_RcvVL")
            recvlElem.set("IntegrityCheck", "1")
            recvlElem.set("Redundancy", "1")
            recvlElem.set("SWPort", "0")
            recvlElem.set("ServiceType", "0")
            recvlElem.set("SkewMax", "100")
            recvlElem.set("VLID", key)
            dstesnamelist = etree.Element("DstESNameList")
            dstesnamelist.set("DstESName", self._hardware)
            recvlElem.append(dstesnamelist)
            icdidset = set()
            for recvport, _ in virtualLinks:
                if recvport.parent().attrib("ID") in icdidset:
                    continue
                icditem = etree.Element("ICDItem")
                icditem.set("ICDID", recvport.parent().attrib("ID"))
                recvlElem.append(icditem)
                icdidset.add(recvport.parent().attrib("ID"))
            # !for
            self._xmlroot.select(".//EndSystemTable")._elem.append(recvlElem)
        # !for
