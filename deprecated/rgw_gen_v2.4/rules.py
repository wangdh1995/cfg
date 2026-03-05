import lxml.etree as etree
import itertools
from errors import Error
from urllib.parse import unquote
# Rules to RGW generation


def printtrace(text, elem):
    print(text, '"{}"[Line{}]'.format(unquote(elem.base), elem.sourceline))

def getproperty(elem, prop, default=None):
    if elem is None:
        return default
    val = elem.get(prop)
    if val is None:
        printtrace(Error.noproperty + '"{}"'.format(prop), elem)
        return default
    else:
        return val
     
def rule1_app_name(xmltree, default='Undefined'):
    """
    xml's root has one and only one 'Name' property stand sfor the name

    Parameters
    ----------
    xmltree : xmltree of file

    Returns
    -------
    name : app name
    """
    name = getproperty(xmltree.getroot(), 'Name')
    if name is None:
        printtrace(Error.noname, xmltree.getroot())
        return default
    return name

def rule1_1_hardware_name(xmltree, default='Undefined'):
    """
    xml's root has one and only one 'Hardware' property stands for App's hosted hardware
    
    Parameters
    ----------
    xmltree : xmltree of file

    Returns
    -------
    name : hardware name
    """
    name = getproperty(xmltree.getroot(), 'Hardware')
    if name is None:
        printtrace(Error.nohardware, xmltree.getroot())
        return default
    return name

def rule1_2_physical_name(xmlelem, default='Undefined'):
    """
    <HFXXPort> must has property 'Physical' stands for physical port name
    """
    support = set(['HFQueuingPort',  'HFSamplingPort', 
                   'A429Port', 'CANPort', 'AnalogPort', 'RS422Port', 
                   'A653SamplingPort',  'A653QueuingPort'])
    if xmlelem.tag in support:
        physical = getproperty(xmlelem, 'Physical')
        if physical is None:
            printtrace(Error.nophysical, xmlelem)
            return default
        return physical
    else:
        printtrace('Unsupported <Port> type, Highly possible is a bug. you should fix it', xmlelem)
        raise Exception('Undefined')

def rule2_switch_names(xmltree):
    """
    Switch names has two different format: XX or XX.XX
    Iterate through elements in xml to get <ACS> <ARS>

    Parameters
    ----------
    xmltree : xmltree of file

    Returns
    -------
    acs : list of unique ACS names, internal switches
    ars : list of unique ARS names, external switches
    """

    acs_elem = xmltree.xpath('/ACS') + xmltree.findall('.//ACS')
    ars_elem = xmltree.xpath('/ARS') + xmltree.findall('.//ARS')

    # ACS name is combined like XXX.XXX
    acs = set([getproperty(x.getparent(), 'Name')+'.'+getproperty(x, 'Name') for x in acs_elem])
    ars = set([getproperty(x, 'Name') for x in ars_elem])
    acs = list(filter(lambda x: x is not None, acs))
    ars = list(filter(lambda x: x is not None, ars))
    return acs + ars


def rule3_catogory_hardwares(file_man, switch_hw):
    """
    Get all <LB> and find internal hardware that connected to switches

    Paramters
    ---------
    switch_hw : list of switch hardware name

    Returns
    -------
    internal_hw : internal hardwares connected to switches
    peripheral_hw : peripheral hardwares not connected to switches

    """
    lbs = []
    for val in file_man.get_all_files():
        lbs += file_man.getxmltree(val).findall('.//LB')

    lb_groups = list(set([getproperty(pr, 'Name')[:getproperty(pr, 'Name').rfind('.')] for pr in lb.iter('Port_Ref')]) for lb in lbs)
    
    switch        = set(switch_hw)
    internal_hw   = set()
    peripheral_hw = set()

    for lb_g in lb_groups:
        if len(switch & lb_g) > 0:
            internal_hw   |= lb_g - switch
        else:
            peripheral_hw |= lb_g - switch
    
    peripheral_hw -= internal_hw
    return sorted(list(internal_hw)), sorted(list(peripheral_hw))

def rule4_category_apps(file_man, internal_hw, peripheral_hw, switches):
    """

    Parameters
    ----------
    internal_hw : list of internal hardwares name

    peripheral_hw : list of peripheral hardwares name

    switches : list of switch hardwares name

    Returns
    -------
    internal_app : list of internal app files

    peripheral_app : list of peripheral app files
    """
    internal_hw   = set(internal_hw) # for accelerate
    peripheral_hw = set(peripheral_hw)

    # app files that has "Hosted Function/Instances/" or "Hosted Application/Instances/" in their file's path
    app_files = iter(x for x in file_man.get_all_files() if ('Instances' in x and ('Hosted Function' in x or 'Hosted Application' in x)))
    internal_apps = []
    peripheral_apps = []
    for path in app_files:
        hw = rule1_1_hardware_name(file_man.getxmltree(path))
        app = rule1_app_name(file_man.getxmltree(path))
        if hw is None:
            continue
        if app is None:
            continue
        if hw in internal_hw and app is not None:
            internal_apps.append(app)
        elif hw in peripheral_hw and app is not None:
            peripheral_apps.append(app)
        elif hw in switches:
            pass
        else:
            print(Error.noconnect, '"{}"'.format(hw))

    return sorted(internal_apps), sorted(peripheral_apps)

def rule5_rdius(internal_hw):
    """
    Find all RDIUs in internal hardwares by names as "RDIU.*"
    """
    return [x for x in internal_hw if x.find('RDIU') == 0]

def rule6_fetch_rp(aunt, app):
    """
    Fetch RP by checking app's class definition

    Paramters
    ---------
    aunt : AUNT
    app : app name

    Returns
    -------
    src_pub_elem_pair : src element pair with <Pub_Ref> element
    """
    support = set(['HFQueuingPort',  'HFSamplingPort', 
                   'A429Port', 'CANPort', 'AnalogPort' 'RS422Port', 
                   'A653SamplingPort',  'A653QueuingPort'])
    def filter_destination(x):
        if x.tag not in support:
            return False
        guiddef = getproperty(x, 'GuidDef')
        if guiddef is None:
            printtrace(Error.noguiddef, x)
            return False
        portdef_ref = aunt.getelem(guiddef)
        if portdef_ref is None:
            printtrace(Error.noguiddefcorres, x)
            return False
        if getproperty(portdef_ref, 'Direction') == 'Destination':
            return True
        else:
            return False

    root = aunt.getroot(app)
    rp_ports = filter(filter_destination, root)
    
    # all <RP>/<Pub_Ref> under ports
    pub_refs = itertools.chain.from_iterable(port.xpath('RP/Pub_Ref') for port in rp_ports)
    
    src_pub_elem_pair = []
    for pub in pub_refs:
        srcguid = getproperty(pub, 'SrcGuid')
        if srcguid is None:
            printtrace(Error.nosrcguid, pub)
            continue
        src_elem = aunt.getelem(srcguid)
        if src_elem is None:
            printtrace(Error.nosrcguidcorres, pub)
            continue
        src_pub_elem_pair.append( (src_elem, pub) ) 
    return src_pub_elem_pair

def rule7_fetch_port_linkage(src_pubref_pairs, RGW_TYPE=None):
    """
    Get port linkages from src_pubref_pairs
    
    Paramters
    ---------
    src_pubref_pairs : src element to pub_ref element

    Returns
    -------
    src_dst_ports : src element's port to pub_ref element's port
    """
    if RGW_TYPE is not None and RGW_TYPE not in ['A429', 'A825', 'Analog', 'RS422', 'A664']:
        raise Exception('Argument Error')

    src_dst_ports = set()
    for src, dst in src_pubref_pairs:
        src_port = rule7_1_port_parent(src)
        dst_port = rule7_1_port_parent(dst)
        if src_port is not None and dst_port is not None:
            src_dst_ports.add( (src_port, dst_port) )

    # filter ports when type is provided
    if 'A664' == RGW_TYPE :
        src_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
        dst_tags = ['A429Port', 'RS422Port']
    elif 'A429' == RGW_TYPE :
        src_tags = ['A429Port']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
    elif 'A825' == RGW_TYPE :
        src_tags = ['CANPort']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
    elif 'Analog' == RGW_TYPE :
        src_tags = ['AnalogPort']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
    elif 'RS422' == RGW_TYPE :
        src_tags = ['RS422Port']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']

    if RGW_TYPE is None:
        return src_dst_ports
    else:
        filter_type = lambda x: (x[0].tag in src_tags and x[1].tag in dst_tags)
        src_dst_ports = list(filter(filter_type, src_dst_ports))
        return src_dst_ports



def rule7_2_fetch_port_linkage(src_pubref_pairs, TYPE=None):
    """
    """
    if TYPE is not None and TYPE not in ['A429_TO_A429', 'A429_TO_A664', 'A664_TO_A429',
                                         'RS422_TO_RS422', 'RS422_TO_A664', 'A664_TO_RS422',
                                         'A664_TO_A664']:
        raise Exception('Argument Error')
    src_dst_ports = set()
    for src, dst in src_pubref_pairs:
        src_port = rule7_1_port_parent(src)
        dst_port = rule7_1_port_parent(dst)
        if src_port is not None and dst_port is not None:
            src_dst_ports.add( (src_port, dst_port) )

    # filter ports when type is provided
    if 'A429_TO_A429' == TYPE :
        src_tags = ['A429Port']
        dst_tags = ['A429Port']
    elif 'A429_TO_A664' == TYPE :
        src_tags = ['A429Port']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
    elif 'A664_TO_A429' == TYPE :
        src_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
        dst_tags = ['A429Port']
    elif 'RS422_TO_RS422' == TYPE :
        src_tags = ['RS422Port']
        dst_tags = ['RS422Port']
    elif 'RS422_TO_A664' == TYPE :
        src_tags = ['RS422Port']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
    elif 'A664_TO_RS422' == TYPE :
        src_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
        dst_tags = ['RS422Port']
    elif 'A664_TO_A664' == TYPE:
        src_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']
        dst_tags = ['HFQueuingPort', 'A653QueuingPort', 'HFSamplingPort', 'A653SamplingPort']

    if TYPE is None:
        return src_dst_ports
    else:
        filter_type = lambda x: (x[0].tag in src_tags and x[1].tag in dst_tags)
        src_dst_ports = list(filter(filter_type, src_dst_ports))
        return src_dst_ports
    



def rule7_1_port_parent(elem):
    """
    Recursively get parent element to root if not found supported ports type
    """
    support = frozenset(['HFQueuingPort', 'HFSamplingPort', 
                   'A429Port', 'CANPort', 'AnalogPort', 'RS422Port', 
                   'A653SamplingPort', 'A653QueuingPort'])
    def port_parent_internal(elem):
        if elem.tag in support: # Issue: 2018-3-13-2 : CANPort Type
            return elem
        if elem.getparent() != None:
            return port_parent_internal(elem.getparent())
        else:
            return None
    
    port = port_parent_internal(elem)
    if port is None:
        # printtrace(Error.noportparent, elem)
        return None
    return port

def rule8_logicalbus_lookup_table(file_man):
    """
    create a quick lookup table for all physical ports linked to RDIU hardware

    Parameters
    ----------
    file_man : FileManger

    Returns
    -------
    retval : dict{ hardware_physical_port_name : string = RDIU_physical_ports : set<string> }
    """
    logicalbuses = [x for x in file_man.get_all_files() if 'LogicalBuses' in x]
    # quick fix
    retval = {}
    lbs = iter(file_man.getxmltree(x).getroot().findall('.//LB') for x in logicalbuses)
    lbs = itertools.chain.from_iterable(lbs)
    for lb in lbs:
        port_group = set(getproperty(pr, 'Name') for pr in lb.iterchildren('Port_Ref'))
        port_group = set(filter(lambda x: x is not None, port_group))
        rdiu_ports = set(name for name in port_group if name.find('RDIU') == 0)
        for port in port_group - rdiu_ports:
            if port not in retval:
                retval[port] = rdiu_ports
            else:
                retval[port] |=  rdiu_ports
    return retval

def rule9_word_parent(elem):
    """
    Structure <A429Word|RS422Word/DP[+]>
    """
    trace_elem = elem
    if elem.tag == 'DP':
        elem = elem.getparent()
    if elem.tag in ['A429Word', 'RS422Word']:
        return elem
    else:
        printtrace(Error.noword, trace_elem)
        return None

def rule9_parentds_a664message_hfxxport(word_elem):
    """
    Vaildation of struct of <HFXXPort/A664Message/DS/XXWord>

    Parameters
    ----------
    word_elem

    Returns
    -------
    ds : DS
    a664message : A664Message
    hfxxport : HFXXPort
    or None if validation is failed
    """
    if word_elem.tag not in ['A429Word', 'RS422Word']:
        printtrace(Error.noword, word_elem)
        return None
    ds = word_elem.getparent()
    if ds is None or ds.tag != 'DS':
        printtrace(Error.nods, ds)
        return None
    a664message = ds.getparent()
    if a664message is None or a664message.tag != 'A664Message':
        printtrace(Error.nomessage, a664message)
        return None
    hfxxport = a664message.getparent()
    if hfxxport is None or hfxxport.tag not in ['A653SamplingPort', 'HFSamplingPort', 'HFQueuingPort']:
        printtrace(Error.nohfxxport, hfxxport)
        return None
    return ds, a664message, hfxxport
    


