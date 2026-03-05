import copy

from lxml import etree
from x3 import x3

from .eselemdefs import *


class Application_Template:
    '''
    generate app.xml template
    '''

    def __init__(self):
        xmlns = 'http://www.windriver.com/vxWorks653/ConfigRecord'
        xsi = 'http://www.w3.org/2001/XMLSchema-instance'
        schemaLocation = 'http://www.windriver.com/vxWorks653/ConfigRecord target/config/xml/cleanschema/Application.xsd'
        application_description = etree.Element('ApplicationDescription')
        application_description.set('xmlns', xmlns)
        application_description.set(
            '{' + xsi + '}schemaLocation', schemaLocation)
        self._root = application_description

    def getroot(self):
        return self._root


class ES_Tepmlate:
    '''
    generate es.xml template
    '''
    GPM_LOCATION_ID = 0

    def __init__(self, hardware):
        self._root = self._generate_es_cfgFileGlobal()
        self._root.append(self._generate_es_endSystemTable(hardware))

    def getroot(self):
        return self._root

    def _generate_es_cfgFileGlobal(self):
        cfgFileGlobal = CfgFileGlobal()
        cfgFileGlobal.CfgFileNo = '1'
        cfgFileGlobal.CfgTableCount = '4'
        cfgFileGlobal.SWPartNum = 'ACT4A-DY20-0003'
        cfgFileGlobal.Date = '20190212'
        cfgFileGlobal.Version = 'v1.2'
        CfgFileGlobal_elem = etree.Element(
            'CfgFileGlobal', cfgFileGlobal.toOrderedDict())
        return CfgFileGlobal_elem

    def _generate_es_endSystemTable(self, hardware):
        endSystemTable = EndSystemTable()
        endSystemTable.Arinc615A = '1'
        endSystemTable.DomainID = '1'
        endSystemTable.IcmpMode = '0'
        endSystemTable.LocationID = str(
            ES_Tepmlate.GPM_LOCATION_ID + 1) if -1 != hardware.find('GPM') else ''
        if -1 != hardware.find('GPM'):
            ES_Tepmlate.GPM_LOCATION_ID = ES_Tepmlate.GPM_LOCATION_ID + 1
        endSystemTable.PortSpeed = '100'
        endSystemTable.SideID = '2'
        endSystemTable.SnmpMode = '1'
        endSystemTable.Name = hardware
        EndSystemTable_elem = etree.Element(
            'EndSystemTable', endSystemTable.toOrderedDict())
        return EndSystemTable_elem


class Module_Template:
    '''
    generate module.xml template
    '''

    def __init__(self):
        xsi = "http://www.w3.org/2001/XMLSchema-instance"
        xmlns = 'http://www.windriver.com/vxWorks653/ConfigRecord'
        xi = 'http://www.w3.org/2001/XInclude'
        NSMAP = {'xi': xi}
        module_handle = etree.Element('Module', nsmap=NSMAP)
        module_handle.set('xmlns', xmlns)
        module_handle.set('{' + xsi + '}schemaLocation',
                          'http://www.windriver.com/vxWorks653/ConfigRecord ../xml/cleanschema/Module.xsd')
        self._root = self._generate_module_template(module_handle)

    def getroot(self):
        return self._root

    def _generate_module_template(self, module_handle):
        module_handle.append(etree.Element('CoreOS'))
        module_handle.append(etree.Element('Applications'))
        module_handle.append(etree.Element('SharedDataRegions'))
        module_handle.append(etree.Element('SharedLibraryRegions'))
        module_handle.append(etree.Element('Partitions'))
        module_handle.append(etree.Element('Schedules'))
        module_handle.append(etree.Element('Connections'))
        module_handle.append(etree.Element('HealthMonitor'))
        module_handle.append(etree.Element('Payloads'))
        self._generate_coreos(module_handle)
        self._generate_sharedlibraryregions(module_handle)
        self._generate_pseudopartition(module_handle)
        self._generate_healthmonitor(module_handle)
        self._generate_payloads(module_handle)
        return module_handle

    def _generate_coreos(self, module_handle):
        xi_include = etree.Element('xi_include')
        xi_include.set('href', 'P2020careri.xml')
        x3(module_handle).select('CoreOS')._elem.append(xi_include)

    def _generate_sharedlibraryregions(self, module_handle):
        sharedlibrary = etree.Element('SharedLibrary')
        sharedlibrary.set('Name', 'pos')
        include = etree.Element('xi_include')
        include.set('href', 'pos.xml')
        sharedlibrary.append(include)
        x3(module_handle).select(
            'SharedLibraryRegions')._elem.append(sharedlibrary)

    def _generate_pseudopartition(self, module_handle):
        pseudopartition = PseudoPartition()
        pseudopartition.Id = '255'
        pseudopartition.Name = 'AfdxDriverPartition'
        pseudopartition.Type = 'IO_PARTITION'
        pseudopartition_elem = etree.Element(
            PseudoPartition.__name__, pseudopartition.toOrderedDict())
        pseudopartitiondescription = etree.Element(
            'PseudoPartitionDescription')
        ports = etree.Element('Ports')
        pseudopartitiondescription.append(ports)
        pseudopartition_elem.append(pseudopartitiondescription)
        x3(module_handle).select(
            './/Partitions')._elem.append(pseudopartition_elem)

    def _generate_healthmonitor(self, module_handle):
        healthmonitor_elem = x3(module_handle).select('.//HealthMonitor')._elem
        healthmonitor_elem.append(self._generate_systemhmtable())
        modulehmtable_partitionhmtable_tuple = self._generate_modulehmtable_partitionhmtable()
        healthmonitor_elem.append(modulehmtable_partitionhmtable_tuple[0])
        healthmonitor_elem.append(modulehmtable_partitionhmtable_tuple[1])

    def _generate_modulehmtable_partitionhmtable(self):
        modulehmtable = etree.Element('ModuleHMTable')
        modulehmtable.set('Name', 'moduleHm')
        partitionhmtable = etree.Element('PartitionHMTable')
        partitionhmtable.set('Name', 'part2Hm')
        systemstate = etree.Element('SystemState')
        erroridactions = [etree.Element('ErrorIDAction') for i in range(18)]
        erroridactions[0].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[0].set('ErrorIdentifier', 'HME_UNKNOWN')
        erroridactions[1].set('ErrorAction', '')
        erroridactions[1].set('ErrorIdentifier', 'HME_NUMERIC_ERROR')
        erroridactions[2].set('ErrorAction', 'hmDH_HME_POWER_FAIL')
        erroridactions[2].set('ErrorIdentifier', 'HME_POWER_FAIL')
        erroridactions[3].set('ErrorAction', 'hmDH_HME_KERNEL')
        erroridactions[3].set('ErrorIdentifier', 'HME_KERNEL')
        erroridactions[4].set('ErrorAction', 'hmDH_EventLog')
        erroridactions[4].set('ErrorIdentifier', 'HME_CONFIG_ERROR')
        erroridactions[5].set('ErrorAction', 'hmDH_HME_INIT_ERROR')
        erroridactions[5].set('ErrorIdentifier', 'HME_INIT_ERROR')
        erroridactions[6].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[6].set('ErrorIdentifier', 'HME_PARTITION_OVERFLOW')
        erroridactions[7].set('ErrorAction', 'hmDH_HME_PARTITION_MODE_SET')
        erroridactions[7].set('ErrorIdentifier', 'HME_PARTITION_MODE_SET')
        erroridactions[8].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[8].set('ErrorIdentifier', 'HME_APEX_INTERNAL_ERROR')
        erroridactions[9].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[9].set('ErrorIdentifier', 'HME_HM_INTERNAL_ERROR')
        erroridactions[10].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[10].set('ErrorIdentifier', 'HME_PORT_INTERNAL_ERROR')
        erroridactions[11].set('ErrorAction', 'hmDH_HME_LOST_TICKS')
        erroridactions[11].set('ErrorIdentifier', 'HME_LOST_TICKS')
        erroridactions[12].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[12].set('ErrorIdentifier', 'HME_HM_ERROR')
        erroridactions[13].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[13].set('ErrorIdentifier', 'HME_HMQ_OVERFLOW')
        erroridactions[14].set('ErrorAction', '')
        erroridactions[14].set('ErrorIdentifier', 'HME_DATA_LOSS')
        erroridactions[15].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[15].set('ErrorIdentifier', 'HME_HM_DEADLINE_MISSED')
        erroridactions[16].set('ErrorAction', 'hmDH_EventLog')
        erroridactions[16].set('ErrorIdentifier', 'HM_MSG')
        erroridactions[17].set('ErrorAction', 'hmDefaultHandler')
        erroridactions[17].set('ErrorIdentifier', 'HME_DEFAULT')
        [systemstate.append(erroridactions[i]) for i in range(18)]
        module_settings = etree.Element('Settings')
        module_settings.set('attributeMask', '0x00000001')
        module_settings.set('errorHandlerQueueThreshold', '0')
        module_settings.set('eventFilterMask', '0x00000000')
        module_settings.set('logEntriesThreshold', '98')
        module_settings.set('maxErrorHandlerQueueDepth', '0')
        module_settings.set('maxLogEntries', '100')
        module_settings.set('maxQueueDepth', '34')
        module_settings.set('notifMaxQueueDepth', '0')
        module_settings.set('notificationHandler', '')
        module_settings.set('queueThreshold', '32')
        module_settings.set('stackSize', '16384')
        modulehmtable.append(systemstate)
        modulehmtable.append(module_settings)
        partitionhmtable.append(copy.deepcopy(systemstate))
        settings = etree.Element('Settings')
        settings.set('attributeMask', '0x00000001')
        settings.set('errorHandlerQueueThreshold', '126')
        settings.set('eventFilterMask', '0xFFFFFFFF')
        settings.set('logEntriesThreshold', '98')
        settings.set('maxErrorHandlerQueueDepth', '128')
        settings.set('maxLogEntries', '100')
        settings.set('maxQueueDepth', '34')
        settings.set('notifMaxQueueDepth', '0')
        settings.set('notificationHandler', '')
        settings.set('queueThreshold', '32')
        settings.set('stackSize', '16384')
        partitionhmtable.append(settings)
        return (modulehmtable, partitionhmtable)

    def _generate_systemhmtable(self):
        systemhmtable = etree.Element('SystemHMTable')
        systemhmtable.set('Name', 'systemHm')
        systemstates = [etree.Element('SystemState') for i in range(3)]
        erroridlevels = [etree.Element('ErrorIDLevel') for i in range(3)]
        systemstates[0].set('SystemState', 'HM_PARTITION_MODE')
        erroridlevels[0].set('ErrorIdentifier', 'HME_DEFAULT')
        erroridlevels[0].set('ErrorLevel', 'HM_PARTITION_LVL')
        systemstates[1].set('SystemState', 'HM_MODULE_MODE')
        erroridlevels[1].set('ErrorIdentifier', 'HME_DEFAULT')
        erroridlevels[1].set('ErrorLevel', 'HM_MODULE_LVL')
        systemstates[2].set('SystemState', 'HM_PROCESS_MODE')
        erroridlevels[2].set('ErrorIdentifier', 'HME_DEFAULT')
        erroridlevels[2].set('ErrorLevel', 'HM_PROCESS_LVL')
        for i in range(3):
            systemstates[i].append(erroridlevels[i])
            systemhmtable.append(systemstates[i])
        # endfor
        return systemhmtable

    def _generate_payloads(self, module_handle):
        core_os_payload = etree.Element('CoreOSPayload')
        config_record_payload = etree.Element('ConfigRecordPayload')
        config_record_payload.set('NameRef', 'configRecord')
        shared_library_payload = etree.Element('SharedLibraryPayload')
        shared_library_payload.set('NameRef', 'pos')
        x3(module_handle).select('Payloads')._elem.append(core_os_payload)
        x3(module_handle).select('Payloads')._elem.append(config_record_payload)
        x3(module_handle).select('Payloads')._elem.append(shared_library_payload)


class Elem_Settings:
    def __init__(self, required_memory_size):
        settings = Settings()
        settings.RequiredMemorySize = required_memory_size
        settings.watchDogDuration = '0.0005'
        settings.syscallPermissions = '0xffffffff'
        settings.selSvrQSize = '0xffffffff'
        settings.numWorkerTasks = '1'
        settings.numStackGuardPages = '0xffffffff'
        settings.numLogMsgs = '0xffffffff'
        settings.numFiles = '0xffffffff'
        settings.numDrivers = '0xffffffff'
        settings.maxGlobalFDs = '10'
        settings.maxEventQStallDuration = 'INFINITE_TIME'
        settings.isrStackSize = '0xffffffff'
        settings.fpExcEnable = '1'
        settings.appsPriority = '-1'
        settings.appsIdleRelinquishEnabled = '0'
        settings.allocDisable = 'true'
        settings.PartitionHMTable = 'part2Hm'
        self._elem = etree.Element(Settings.__name__, settings.toOrderedDict())


class Switch_Template:
    def __init__(self):
        root = etree.Element('SwitchEndSystemConfiguration')
        root.set('ESLoadPN', 'ABC')
        root.set('InputCRC32', '244D14E3')
        root.set('XsdVersion', '1002545-002')
        root.append(etree.Element('EndSystem'))
        root.append(etree.Element('VLs'))
        root.append(etree.Element('ICMPBindings'))
        root.append(etree.Element('SNMPBindings'))
        root.append(etree.Element('ApplicationPorts'))
        self._elem = root

    def getroot(self):
        return self._elem
