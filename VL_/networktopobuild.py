from lxml import etree
from quixote.core import qlog
from x3 import x3, x3_group, xml2file, xml2tree
from .swtopelemdefs import *
import os

def buid_network_top(switnetcfg_elem:x3,outptah:str):
    SwitchConfig_elem = etree.Element("SwitchConfig")
    Switches_elem = etree.Element("Switches")
    SwitchConfig_elem.append(Switches_elem)
    for swit in  x3(switnetcfg_elem).selectall(".//Switch"):
        switch  = Switch_Top()
        switch.Name = swit.attrib("Name")
        switch.Network = swit.attrib("Network")
        Switch_elem = etree.Element('Switch', switch.toOrderedDict())
        Switches_elem.append(Switch_elem)

        AswPhysPorts_elem = etree.Element('AswPhysPorts')
        Switch_elem.append(AswPhysPorts_elem)
        
        for aswphys in swit.selectall("AswPhysPorts//AswPhysPort"):
            AswPhysPort = AswPhysPort_Top()
            AswPhysPort.Name = aswphys.attrib("Name")
            AswPhysPort.LinkedHwName = "-1" if aswphys.attrib("LinkedHwName")=="" else aswphys.attrib("LinkedHwName")
            AswPhysPort.LinkedHwPort = "-1" if aswphys.attrib("LinkedHwPort")=="" else aswphys.attrib("LinkedHwPort")
            AswPhysPort.PortID = aswphys.attrib("PortID")
            AswPhysPort.Speed = aswphys.attrib("Speed")
            AswPhysPort_elem = etree.Element('AswPhysPort', AswPhysPort.toOrderedDict())
            AswPhysPorts_elem.append(AswPhysPort_elem)
    
    EndSystems_elem = etree.Element("EndSystems")
    SwitchConfig_elem.append(EndSystems_elem)
    for endsys in  x3(switnetcfg_elem).selectall(".//EndSystem"):
        EndSystem = EndSystem_Top()
        EndSystem.Name = endsys.attrib("Name")
        EndSystem_elem = etree.Element('EndSystem', EndSystem.toOrderedDict())
        EndSystems_elem.append(EndSystem_elem)
        AesPhysPorts_elem = etree.Element('AesPhysPorts')
        EndSystem_elem.append(AesPhysPorts_elem)
        for aesphysport in endsys.selectall("AesPhysPorts//AesPhysPort"):
           AesPhysPort = AesPhysPort_Top()
           AesPhysPort.Name = aesphysport.attrib("Name")
           AesPhysPort.Speed = aesphysport.attrib("Speed")
           AesPhysPort_elem = etree.Element('AesPhysPort', AesPhysPort.toOrderedDict())
           AesPhysPorts_elem.append(AesPhysPort_elem)
    
    qlog.info("writing xml {}...".format(outptah))
    xml2file(SwitchConfig_elem, outptah)










