from x3 import x3, xml2tree, xml2file
from lxml import etree
from typing import List, Tuple
from .log import logger
from shutil import copyfile
import os
from .CalculateMulticastIP import UD, samplingPorts, queuingPorts, strtohex
from common.operation import recursive_parent

class GpmBuilder:
    def __init__(self, root, filepath, scheduleRoot, sendInfo, recvInfo, partitionInfo, hardware, tpfiles):
        self._xmlroot = x3(root)
        self._filepath = filepath
        self._scheduleRoot = scheduleRoot
        self._portsTuple: List[Tuple[x3, x3]] = []
        self._portsTuple.extend(sendInfo)
        self._portsTuple.extend(recvInfo)
        self._partitionInfo = partitionInfo
        self._hardware = hardware
        self._tpfiles = tpfiles


    def buildAll(self):
        self.buildtempldate()
        self.buildPartitionPorts(self._xmlroot.select(".//Partitions")._elem)
        self.buildSchedules(self._xmlroot.select(".//Schedules")._elem)
        self.buildConnections(self._xmlroot.select(".//Connections")._elem)
        self.buildHealthMonitor(self._xmlroot.select(".//HealthMonitor")._elem)
        self.buildPartitions()
        xml2file(self._xmlroot._elem, self._filepath)
        self.xiIncludeWrap()
        if self._tpfiles != None:
            self.writetpfiles()


    def xiIncludeWrap(self):
        with open(self._filepath, 'r') as readfilehandle:
            lines = readfilehandle.readlines()
            for index, line in enumerate(lines):
                lines[index] = line.replace('xi_include', 'xi:include')
            # endfor
        with open(self._filepath, 'w') as writefilehandle:
            writefilehandle.writelines(lines)


    def writetpfiles(self):
        dir = os.path.dirname(os.path.abspath(self._filepath))
        for filepath in self._tpfiles:
            filename = os.path.basename(filepath)
            dst = os.path.join(dir, filename)
            copyfile(filepath, dst)


    def buildPartitions(self):
        def buildApplications(elem):
            for partitioninfo in self._partitionInfo:
                applicationElem = etree.Element("Application")
                applicationElem.set("Name", partitioninfo.attrib("Name"))
                appInclude = etree.Element("xi_include")
                appInclude.set("href", partitioninfo.attrib("Name") + ".xml")
                applicationElem.append(appInclude)
                elem.append(applicationElem)

        def buildPartition(elem):
            for partitioninfo in self._partitionInfo:
                partitionElem = etree.Element("Partition")
                partitionElem.set("Name", partitioninfo.attrib("Name"))
                partitionElem.set("Id", partitioninfo.attrib("PartitionId"))
                PartitionDescription = etree.Element("PartitionDescription")
                partitionElem.append(PartitionDescription)
                Application = etree.Element("Application")
                Application.set("NameRef", partitioninfo.attrib("Name"))
                SharedLibraryRegion = etree.Element("SharedLibraryRegion")
                SharedLibraryRegion.set("NameRef", "pos")
                Settings = etree.Element("Settings")
                Settings.set("PartitionHMTable", "part2Hm")
                if partitioninfo.attrib("RequiredMemorySize", "-1") != "-1":
                    Settings.set("RequiredMemorySize", strtohex(partitioninfo.attrib("RequiredMemorySize")))
                else:
                     Settings.set("RequiredMemorySize","0x00633000")
                Settings.set("allocDisable", "true")
                Settings.set("appsIdleRelinquishEnabled", "0")
                Settings.set("appsPriority", "-1")
                Settings.set("fpExcEnable", "1")
                Settings.set("isrStackSize", "0xffffffff")
                Settings.set("maxEventQStallDuration", "INFINITE_TIME")
                Settings.set("maxGlobalFDs", "10")
                Settings.set("numDrivers", "0xffffffff")
                Settings.set("numFiles", "0xffffffff")
                Settings.set("numLogMsgs", "0xffffffff")
                Settings.set("numStackGuardPages", "0xffffffff")
                Settings.set("numWorkerTasks", "1")
                Settings.set("selSvrQSize", "0xffffffff")
                Settings.set("syscallPermissions", "0xffffffff")
                Settings.set("watchDogDuration", "0.0005")
                PartitionDescription.append(Application)
                PartitionDescription.append(SharedLibraryRegion)
                PartitionDescription.append(Settings)
                elem.append(partitionElem)

        def buildPayloads(elem):
            CoreOSPayload = etree.Element("CoreOSPayload")
            ConfigRecordPayload = etree.Element("ConfigRecordPayload")
            ConfigRecordPayload.set("NameRef", "configRecord")
            SharedLibraryPayload = etree.Element("SharedLibraryPayload")
            SharedLibraryPayload.set("NameRef", "pos")
            elem.append(CoreOSPayload)
            elem.append(ConfigRecordPayload)
            elem.append(SharedLibraryPayload)
            for partitioninfo in self._partitionInfo:
                PartitionPayload = etree.Element("PartitionPayload")
                PartitionPayload.set("NameRef", partitioninfo.attrib("Name"))
                elem.append(PartitionPayload)
            # !for
        buildApplications(self._xmlroot.select(".//Applications")._elem)
        buildPartition(self._xmlroot.select(".//Partitions")._elem)
        buildPayloads(self._xmlroot.select(".//Payloads")._elem)



    def buildtempldate(self):
        CoreOSElem = etree.Element("CoreOS")
        coreosInclude = etree.Element("xi_include")
        coreosInclude.set("href", "P2020careri.xml")
        CoreOSElem.append(coreosInclude)
        ApplicationsElem = etree.Element("Applications")
        SharedDataRegionsElem = etree.Element("SharedDataRegions")
        SharedLibraryRegionsElem = etree.Element("SharedLibraryRegions")
        SharedLibraryElem = etree.Element("SharedLibrary")
        SharedLibraryElem.set("Name", "pos")
        sharedlibraryInclude = etree.Element("xi_include")
        sharedlibraryInclude.set("href", "pos.xml")
        SharedLibraryElem.append(sharedlibraryInclude)
        SharedLibraryRegionsElem.append(SharedLibraryElem)
        PartitionsElem = etree.Element("Partitions")
        SchedulesElem = etree.Element("Schedules")
        ConnectionsElem = etree.Element("Connections")
        HealthMonitorElem = etree.Element("HealthMonitor")
        PayloadsElem = etree.Element("Payloads")
        self._xmlroot._elem.append(CoreOSElem)
        self._xmlroot._elem.append(ApplicationsElem)
        self._xmlroot._elem.append(SharedDataRegionsElem)
        self._xmlroot._elem.append(SharedLibraryRegionsElem)
        self._xmlroot._elem.append(PartitionsElem)
        self._xmlroot._elem.append(SchedulesElem)
        self._xmlroot._elem.append(ConnectionsElem)
        self._xmlroot._elem.append(HealthMonitorElem)
        self._xmlroot._elem.append(PayloadsElem)


    def buildHealthMonitor(self, elem):
        def buildSystem(SystemHMTableElem):
            SystemStates = ["HM_PARTITION_MODE", "HM_MODULE_MODE", "HM_PROCESS_MODE"]
            ErrorLevels = ["HM_PARTITION_LVL", "HM_MODULE_LVL", "HM_PROCESS_LVL"]
            for i in range(3):
                SystemStateElem = etree.Element("SystemState")
                SystemStateElem.set("SystemState", SystemStates[i])
                ErrorIDLevelElem = etree.Element("ErrorIDLevel")
                ErrorIDLevelElem.set("ErrorIdentifier", "HME_DEFAULT")
                ErrorIDLevelElem.set("ErrorLevel", ErrorLevels[i])
                SystemStateElem.append(ErrorIDLevelElem)
                SystemHMTableElem.append(SystemStateElem)
        def buildModule(ModuleHMTableElem):
            SystemStateElem = etree.Element("SystemState")
            ErrorActions = ["hmDefaultHandler", "", "hmDH_HME_POWER_FAIL", "hmDH_HME_KERNEL", "hmDH_EventLog", "hmDH_HME_INIT_ERROR", "hmDefaultHandler",
                            "hmDH_HME_PARTITION_MODE_SET", "hmDefaultHandler", "hmDefaultHandler", "hmDefaultHandler", "hmDH_HME_LOST_TICKS", "hmDefaultHandler",
                            "hmDefaultHandler", "", "hmDefaultHandler", "hmDH_EventLog", "hmDefaultHandler", ]
            ErrorIdentifiers = ["HME_UNKNOWN", "HME_NUMERIC_ERROR", "HME_POWER_FAIL", "HME_KERNEL", "HME_CONFIG_ERROR", "HME_INIT_ERROR", "HME_PARTITION_OVERFLOW",
                                "HME_PARTITION_MODE_SET", "HME_APEX_INTERNAL_ERROR", "HME_HM_INTERNAL_ERROR", "HME_PORT_INTERNAL_ERROR", "HME_LOST_TICKS", "HME_HM_ERROR",
                                "HME_HMQ_OVERFLOW", "HME_DATA_LOSS", "HME_HM_DEADLINE_MISSED", "HM_MSG", "HME_DEFAULT", ]
            for i in range(18):
                ErrorIDAction = etree.Element("ErrorIDAction")
                ErrorIDAction.set("ErrorAction", ErrorActions[i])
                ErrorIDAction.set("ErrorIdentifier", ErrorIdentifiers[i])
                SystemStateElem.append(ErrorIDAction)
            ModuleHMTableElem.append(SystemStateElem)
            settings = etree.Element("Settings")
            settings.set("attributeMask", "0x00000001")
            settings.set("errorHandlerQueueThreshold", "0")
            settings.set("eventFilterMask", "0x00000000")
            settings.set("logEntriesThreshold", "98")
            settings.set("maxErrorHandlerQueueDepth", "0")
            settings.set("maxLogEntries", "100")
            settings.set("maxQueueDepth", "34")
            settings.set("notifMaxQueueDepth", "0")
            settings.set("notificationHandler", "")
            settings.set("queueThreshold", "32")
            settings.set("stackSize", "16384")
            ModuleHMTableElem.append(settings)
        def buildPartition(PartitionHMTableElem):
            SystemStateElem = etree.Element("SystemState")
            ErrorActions = ["hmDefaultHandler", "", "hmDH_HME_POWER_FAIL", "hmDH_HME_KERNEL", "hmDH_EventLog", "hmDH_HME_INIT_ERROR", "hmDefaultHandler",
                            "hmDH_HME_PARTITION_MODE_SET", "hmDefaultHandler", "hmDefaultHandler", "hmDefaultHandler", "hmDH_HME_LOST_TICKS", "hmDefaultHandler",
                            "hmDefaultHandler", "", "hmDefaultHandler", "hmDH_EventLog", "hmDefaultHandler", ]
            ErrorIdentifiers = ["HME_UNKNOWN", "HME_NUMERIC_ERROR", "HME_POWER_FAIL", "HME_KERNEL", "HME_CONFIG_ERROR", "HME_INIT_ERROR", "HME_PARTITION_OVERFLOW",
                                "HME_PARTITION_MODE_SET", "HME_APEX_INTERNAL_ERROR", "HME_HM_INTERNAL_ERROR", "HME_PORT_INTERNAL_ERROR", "HME_LOST_TICKS", "HME_HM_ERROR",
                                "HME_HMQ_OVERFLOW", "HME_DATA_LOSS", "HME_HM_DEADLINE_MISSED", "HM_MSG", "HME_DEFAULT", ]
            for i in range(18):
                ErrorIDAction = etree.Element("ErrorIDAction")
                ErrorIDAction.set("ErrorAction", ErrorActions[i])
                ErrorIDAction.set("ErrorIdentifier", ErrorIdentifiers[i])
                SystemStateElem.append(ErrorIDAction)
            settings = etree.Element("Settings")
            settings.set("attributeMask", "0x00000001")
            settings.set("errorHandlerQueueThreshold", "126")
            settings.set("eventFilterMask", "0xFFFFFFFF")
            settings.set("logEntriesThreshold", "98")
            settings.set("maxErrorHandlerQueueDepth", "128")
            settings.set("maxLogEntries", "100")
            settings.set("maxQueueDepth", "34")
            settings.set("notifMaxQueueDepth", "0")
            settings.set("notificationHandler", "")
            settings.set("queueThreshold", "32")
            settings.set("stackSize", "16384")
            PartitionHMTableElem.append(SystemStateElem)
            PartitionHMTableElem.append(settings)
        SystemHMTableElem = etree.Element("SystemHMTable")
        SystemHMTableElem.set("Name", "systemHm")
        ModuleHMTableElem = etree.Element("ModuleHMTable")
        ModuleHMTableElem.set("Name", "moduleHm")
        PartitionHMTable = etree.Element("PartitionHMTable")
        PartitionHMTable.set("Name", "part2Hm")
        buildSystem(SystemHMTableElem)
        buildModule(ModuleHMTableElem)
        buildPartition(PartitionHMTable)
        elem.append(SystemHMTableElem)
        elem.append(ModuleHMTableElem)
        elem.append(PartitionHMTable)

    def buildPartitionPorts(self, elem):
        PseudoPartitionElem = etree.Element("PseudoPartition")
        PseudoPartitionElem.set("Id", "255")
        PseudoPartitionElem.set("Name", "AfdxDriverPartition")
        PseudoPartitionElem.set("Type", "IO_PARTITION")
        PseudoPartitionDescriptionElem = etree.Element("PseudoPartitionDescription")
        PseudoPartitionElem.append(PseudoPartitionDescriptionElem)
        portsElem = etree.Element("Ports")
        PseudoPartitionDescriptionElem.append(portsElem)

        for portref, icdport in self._portsTuple:
            if icdport.tag in queuingPorts:
                port = etree.Element("QueuingPort")
            elif icdport.tag in samplingPorts:
                port = etree.Element("SamplingPort")
            else:
                logger.error("Tag error in {0}, lineno: {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            # !if
            port.set("Attribute", "PSEUDO_PORT")
            if icdport.attrib("Direction").upper() == "SOURCE":
                port.set("Direction", "DESTINATION")
                name = "pseudoport_a664_tx_" + portref.parent().attrib("ID")
            elif icdport.attrib("Direction").upper() == "DESTINATION":
                port.set("Direction", "SOURCE")
                name = "pseudoport_a664_rx_" + portref.parent().attrib("ID")
            else:
                logger.error("Direction error in {0}, lineno: {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            port.set("DriverName", "a664_driver")
            if "-1" == icdport.attrib("MessageSize"):
                support_porttags = frozenset(["HFQueuingPort", "HFSamplingPort", "A653SamplingPort", "A653QueuingPort"])
                icdsendport = recursive_parent(icdport.parent(), tags=support_porttags)
                port.set("MessageSize", icdsendport.attrib("MessageSize"))
            else:
                port.set("MessageSize", icdport.attrib("MessageSize"))
            port.set("Name", name)
            if icdport.tag in queuingPorts:
                port.set("Protocol", "RECEIVER_DISCARD" if icdport.attrib("Direction") == "Destination" else "NOT_APPLICABLE")
                port.set("QueueLength", icdport.attrib("QueueLength"))
            elif icdport.tag in samplingPorts:
                try:
                    refreshrate = str(int(icdport.attrib('RefreshPeriod')) / 1000)
                except ValueError:
                    logger.error("RefreshPeriod is not a number, {0} : {1}".format(icdport._elem.base, icdport._elem.sourceline))
                    continue
                port.set("RefreshRate", refreshrate)
            else:
                logger.error("Tag error in {0}, lineno: {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            # !if
            portsElem.append(port)
        # !for
        elem.append(PseudoPartitionElem)

    def buildTemplateSchedule(self):
        Schedule = etree.Element("Schedule")
        Schedule.set("Id", "0")
        for partition in self._partitionInfo:
            PartitionWindow = etree.Element("PartitionWindow")
            PartitionWindow.set("Duration", "0.01")
            PartitionWindow.set("PartitionNameRef", partition.attrib("Name"))
            PartitionWindow.set("ReleasePoint", "1")
            Schedule.append(PartitionWindow)
        PartitionWindow = etree.Element("PartitionWindow")
        PartitionWindow.set("Duration", "0.01")
        PartitionWindow.set("PartitionNameRef", "SPARE")
        PartitionWindow.set("ReleasePoint", "1")
        Schedule.append(PartitionWindow)
        return Schedule


    def buildSchedules(self, elem):
        gpmRoots = [gpm for gpm in self._scheduleRoot.selectall(".//GPM") if gpm.attrib("Name") == self._hardware]
        if len(gpmRoots) != 1:
            logger.error("cannot find GPM {0} in {1}".format(self._hardware, self._scheduleRoot._elem.base))
            return
        gpmRoot = gpmRoots[0]
        # 没有GPM分区配置的话，自己生成
        if 0 == len(gpmRoot.selectall(".//GPMSchedule")):
            elem.append(self.buildTemplateSchedule())
            return
        for GPMSchedule in gpmRoot.selectall(".//GPMSchedule"):
            Schedule = etree.Element("Schedule")
            Schedule.set("Id", GPMSchedule.attrib("ScheduleID"))
            for ScheduleWindow in GPMSchedule.selectall(".//ScheduleWindow"):
                PartitionWindow = etree.Element("PartitionWindow")
                try:
                    duration = str(float(ScheduleWindow.attrib('WindowDuration'))/1000)
                except ValueError:
                    logger.error("WindowDuration is not Number in {} : {}".format(ScheduleWindow._elem.base, ScheduleWindow._elem.sourceline))
                    continue
                PartitionWindow.set("Duration", duration)
                PartitionWindow.set("PartitionNameRef", ScheduleWindow.attrib("Name"))
                PartitionWindow.set("ReleasePoint", "1")
                Schedule.append(PartitionWindow)
            # !for
            elem.append(Schedule)
        # !for


    def buildConnections(self, elem):
        for i, (portref, icdport) in enumerate(self._portsTuple):
            channelElem = etree.Element("Channel")
            channelElem.set("Id", str(i+1))
            sourceElem = etree.Element("Source")
            dstElem = etree.Element("Destination")
            if icdport.attrib("Direction").upper() == "SOURCE":
                dstElem.set("PartitionNameRef", "AfdxDriverPartition")
                dstElem.set("PortNameRef", "pseudoport_a664_tx_" + portref.parent().attrib("ID"))
                sourceElem.set("PartitionNameRef", icdport.parent().attrib("Name"))
                sourceElem.set("PortNameRef", icdport.attrib("Name"))
            elif icdport.attrib("Direction").upper() == "DESTINATION":
                dstElem.set("PartitionNameRef", icdport.attrib("PartitionName"))
                dstElem.set("PortNameRef", icdport.attrib("Name"))
                sourceElem.set("PartitionNameRef", "AfdxDriverPartition")
                sourceElem.set("PortNameRef", "pseudoport_a664_rx_" + portref.parent().attrib("ID"))
            else:
                logger.error("Direction error in {0}, lineno: {1}".format(icdport._elem.base, icdport._elem.sourceline))
                continue
            channelElem.append(sourceElem)
            channelElem.append(dstElem)
            elem.append(channelElem)
        # !for


