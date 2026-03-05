from lxml import etree
from .log import logger
from typing import Dict, List, Tuple
from x3 import x3, xml2file

from .CalculateMulticastIP import UD, samplingPorts, queuingPorts, strtohex
from common.operation import recursive_parent

class GpmApplicationBuilder:
    def __init__(self, filepath, hardware, sendInfo, recvInfo, application):
        self._filepath = filepath
        self._hardware = hardware
        self._portsTuples: List[Tuple[x3, x3]] = []
        self._portsTuples.extend(sendInfo)
        self._portsTuples.extend(recvInfo)
        self._application = application

    def buildAll(self):
        self.buildHeader()
        self.buildMemorysize()
        self.buildPorts()
        xml2file(self._xmlroot, self._filepath)

    def buildHeader(self):
        xmlns = 'http://www.windriver.com/vxWorks653/ConfigRecord'
        xsi = 'http://www.w3.org/2001/XMLSchema-instance'
        schemaLocation = 'http://www.windriver.com/vxWorks653/ConfigRecord target/config/xml/cleanschema/Application.xsd'
        ApplicationDescription = etree.Element('ApplicationDescription')
        ApplicationDescription.set('xmlns', xmlns)
        ApplicationDescription.set(
            '{' + xsi + '}schemaLocation', schemaLocation)
        self._xmlroot = ApplicationDescription
        # self._xmlroot = etree.Element("ApplicationDescription")

    def buildPorts(self):
        ports = etree.Element("Ports")
        for portref, icdport in self._portsTuples:
            if icdport.tag in samplingPorts:
                portElem = etree.Element("SamplingPort")
            elif icdport.tag in queuingPorts:
                portElem = etree.Element("QueuingPort")
            else:
                logger.error("tag error in {0} : {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            # !if
            portElem.set("Direction", icdport.attrib("Direction").upper())
            portElem.set("MessageSize", icdport.attrib("MessageSize"))
            if "-1" == icdport.attrib("MessageSize"):
                support_porttags = frozenset(["HFQueuingPort", "HFSamplingPort", "A653SamplingPort", "A653QueuingPort"])
                icdsendport = recursive_parent(icdport.parent(), tags=support_porttags)
                portElem.set("MessageSize", icdsendport.attrib("MessageSize"))
            else:
                portElem.set("MessageSize", icdport.attrib("MessageSize"))
            portElem.set("Name", icdport.attrib("Name"))
            if icdport.tag in samplingPorts:
                try:
                    refreshrate = str(int(icdport.attrib('RefreshPeriod')) / 1000)
                except ValueError:
                    logger.error("RefreshPeriod is not Number, {0}: {1}".format(icdport._elem.base, icdport._elem.sourceline))
                    continue
                portElem.set("RefreshRate", refreshrate)
            elif icdport.tag in queuingPorts:
                portElem.set("Protocol", "NOT_APPLICABLE" if icdport.attrib("Direction").upper() == "DESTINATION" else "RECEIVER_DISCARD")
                portElem.set("QueueLength", icdport.attrib("QueueLength"))
            else:
                logger.error("tag error in {0} : {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            # !if
            ports.append(portElem)
        # !for
        self._xmlroot.append(ports)

    def buildMemorysize(self):
        MemorySize = etree.Element("MemorySize")
        MemoryBssSize = self._application.attrib("MemoryBssSize", "-1")
        MemoryDataSize = self._application.attrib("MemoryDataSize", "-1")
        MemoryPersistentBssSize = self._application.attrib("MemoryPersistentBssSize", "-1")
        MemoryPersistentDataSize = self._application.attrib("MemoryPersistentDataSize", "-1")
        MemoryRoDataSize = self._application.attrib("MemoryRoDataSize", "-1")
        MemoryTextSize = self._application.attrib("MemoryTextSize", "-1")

        MemorySize.set("MemorySizeBss", MemoryBssSize == "-1" and "0x00002000" or strtohex(MemoryBssSize))
        MemorySize.set("MemorySizeData", MemoryDataSize == "-1" and "0x00002000" or strtohex(MemoryDataSize))
        MemorySize.set("MemorySizePersistentBss", MemoryPersistentBssSize == "-1" and "0x00004000" or strtohex(MemoryPersistentBssSize))
        MemorySize.set("MemorySizePersistentData", MemoryPersistentDataSize == "-1" and "0x00000000" or strtohex(MemoryPersistentDataSize))
        MemorySize.set("MemorySizeRoData", MemoryRoDataSize == "-1" and "0x00010000" or strtohex(MemoryRoDataSize))
        MemorySize.set("MemorySizeText", MemoryTextSize == "-1" and "0x00008000" or strtohex(MemoryTextSize))

        self._xmlroot.append(MemorySize)