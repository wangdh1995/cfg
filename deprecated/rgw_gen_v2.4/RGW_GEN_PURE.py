"""
/*****************************************************************************************
 **
 **  @author    ZiJian Jiang
 **  @date      02.23.2018
 **  @brief     Source code for RGW file generation
 **  @version   0.2.5
 **  @copyright Copyright (C) 2018 The Connect Company Ltd. All rights reserved.
 **
 *****************************************************************************************/
"""



import os
import glob
import re
import copy
from collections import OrderedDict
from lxml import etree
import itertools
import math
import uuid
import random

import argparse

# utils
from util import *
import utilxml
import rules as RULE
from rules import getproperty, printtrace
from errors import Error
from urllib.parse import unquote

# import matplotlib.pyplot as plt

DEBUG = False

ICDPath =  "Files"

# DICR = 'ICD_V2.03'
# DICR = 'ModelAll'
# DICR = 'BP1.1'
DICR = 'Model System Elements'
# DICR = 'BP0.8'

CWD = os.path.join(os.getcwd(), ICDPath, DICR)

OUTDIR = "rgw_gen_v2.4_out"
INPUT_TYPE       =  DICR

# versions
SOFTWARE_VERSION = '0.3.0'

# fill back data flow to ICD
A429_TO_A664_DATAFLOW_INSERT_MAP = {}
A664_TO_A429_DATAFLOW_INSERT_MAP = {}
A825_TO_A664_DATAFLOW_INSERT_MAP = {}
A664_TO_A825_DATAFLOW_INSERT_MAP = {}
Analog_TO_A664_DATAFLOW_INSERT_MAP = {}
A664_TO_Analog_DATAFLOW_INSERT_MAP = {}
RS422_TO_A664_DATAFLOW_INSERT_MAP = {}
A664_TO_RS422_DATAFLOW_INSERT_MAP = {}


class RouteBuilder:
    """
    Route Builder
    """

    PORT = set(['HFQueuingPort', 'HFSamplingPort', 'A429Port', 'CANPort', 'AnalogPort', 'RS422Port', 'A653SamplingPort', 'A653QueuingPort'])
    
    def __init__(self):
        self._elem_deltas = None
        self._all_rgw_rp_gw_pub_ref_guid_set = set(('', '')) # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message

    def clear_buffer(self):
        self._elem_deltas = None


    def getdeltas(self, _dst_ins_files, *, type_):
        """
        Find all instances in [dst_ins_files], extract 
        (A653SamplingPort|HFSamplingPort|A653QueuingPort|HFQueuingPort)/RP/Pub_Ref information.
        Get "SrcName" first word to get application name(file name) and look for the SrcGuid to find <_Element>.
        There are two categories of source element (A429Word|DP). If <A429Word> is the source so this <RP> is made of whole word,
        if <DP> is the source so this <RP> is made of one <DP> in its <A429Word>.
        
        A429Port                                   A653SamplingPort|HFSamplingPort|A653QueuingPort|HFQueuingPort
        |- A429Channel                             |- RP
            |- A429Word   ------------------>         |- Pub_Ref
        ...                                        ...
            |- A429Word                             |- RP
                |- DP     ------------------>         |- Pub_Ref

        <RS422> is similar
        RS422Port                                   A653SamplingPort|HFSamplingPort|A653QueuingPort|HFQueuingPort
        |- RS422Message                             |- RP
            |- RS422Word    ------------------>        |- Pub_Ref
        ...                                        ...
            |- RS422Word                            |- RP
               |- DP        ------------------>        |- Pub_Ref
        """
        #    port_paris                elem_pub_ref_pairs
        # [[(port_elem, port_elem)], [(DP|XXWord, Pub_Ref)]]
        iterator = iter(RULE.rule6_fetch_rp(AUNT, path) for path in _dst_ins_files)
        elem_pairs = list(itertools.chain.from_iterable(iterator))
        port_pairs = RULE.rule7_fetch_port_linkage(elem_pairs, type_)

        port_deltas = fold_tuplelist(port_pairs)
        elem_deltas = fold_tuplelist(elem_pairs)

        return port_deltas, elem_deltas

    def getdeltas_V2(self, _dst_ins_files, *, type_):
        iterator = iter(RULE.rule6_fetch_rp(AUNT, path) for path in _dst_ins_files)
        elem_pairs = list(itertools.chain.from_iterable(iterator))
        if len(elem_pairs) == 0: return None
        port_pairs = RULE.rule7_2_fetch_port_linkage(elem_pairs, type_)
        if len(port_pairs) == 0: return None
        port_deltas = fold_tuplelist(port_pairs)
        elem_deltas = fold_tuplelist(elem_pairs)

        return port_deltas, elem_deltas

    def get_linked_src_ports(self, _port_deltas, _linked_rdiu):
        """
        Filter ports according to physical link, all the linkage information is in logicbusses files.
        """
        linked = []
        for src, dst_list in _port_deltas.items():
            physical = RULE.rule1_2_physical_name(src)
            if physical is None:
                continue
            linked_ports = GLOB.var.PORT_LOOKUP.get(physical, None)
            if linked_ports is None:
                print(Error.nolb, physical)
                continue
            for x in linked_ports:
                if x.find(_linked_rdiu) == 0:
                    linked.append((src, dst_list))
        return linked
    
    def find_linked_dst_ports(self, _port_deltas, _linked_RDIU):
        """
        """
        def filter_linked_ports(dst_list):
            retval = []
            for dst in dst_list:
                physical = RULE.rule1_2_physical_name(dst)
                if physical is None:
                    continue
                linked_ports = GLOB.var.PORT_LOOKUP.get(physical, None)
                if linked_ports is None:
                    print(Error.nolb, physical)
                    continue
                for x in linked_ports:
                    if x.find(_linked_RDIU) == 0:
                        retval.append(dst)
                        break
            return retval

        retval = []
        for src, dst_list in _port_deltas.items():
            new_dst_list = filter_linked_ports(dst_list)
            if len(new_dst_list) != 0:
                retval.append((src, new_dst_list))
    
        return retval

    def create_RemoteGateway(self, *, type_, rdiu_name, rdiu_ipaddress):
        """
        """
        root = RemoteGateway()
        match = re.search(r'\d+$', rdiu_name)
        idx = match.group() if match is not None else ''
        if type_ not in ['A429', 'A825','Analog', 'RS422', 'A664']:
            raise Exception('No appropriate type found!')

        root.Name = 'RGW{0}_{1}_In'.format(idx, type_)
        root.XsdVersion = '1.0'
        root.Hardware = rdiu_name
        # root.IpAddress = rdiu_ipaddress

        # if type_ == 'A429':
        #     root.IpAddress = root.IpAddress[:root.IpAddress.rfind('.')] + '.4'
        # elif type_ == 'A825':
        #     root.IpAddress = root.IpAddress[:root.IpAddress.rfind('.')] + '.5'
        # elif type_ == 'Analog':
        #     root.IpAddress = root.IpAddress[:root.IpAddress.rfind('.')] + '.6'
        # elif type_ == 'RS422':
        #     root.IpAddress = root.IpAddress[:root.IpAddress.rfind('.')] + '.3'
        # elif type_ == 'A664':
        #     root.IpAddress = root.IpAddress[:root.IpAddress.rfind('.')] + '.2'

        return etree.Element('RemoteGateway', root.toOrderedDict())

    def create_src_ports(self, _linked_ports, *, type_):
        retval = []
        if type_ == 'A429':
            port_type_str = 'A429Port'
        elif type_ == 'A825':
            port_type_str = 'CANPort'
        elif type_ == 'Analog':
            port_type_str = 'AnalogPort'
        elif type_ == 'RS422':
            port_type_str = 'RS422Port'
        else:
            raise ValueError('Type not founded')


        # build A429/RS422 & A825/Analog elemes
        for src, _ in _linked_ports:
            physical = RULE.rule1_2_physical_name(src)
            if DEBUG and re.search('^RDIU.', physical) is None: # extra check
                raise Exception('Undefined')

            src_ins_name   = RULE.rule1_app_name(src.getroottree())
            src_class_port = AUNT.getclassdef(src)
            if src_class_port is None:
                continue

            if type_ in ['A429', 'RS422']:
                elem                 = TypePort()
                elem.Name            = 'pi'+getproperty(src, 'Name', 'poUndefined')[2:]+'_'+src_ins_name

                elem.ActivityTimeout = src_class_port.attrib.get('ActivityTimeout') or str(int(getproperty(src_class_port, 'RefreshPeriod', '0')) * 3)
                # elem.ActivityTimeout = getproperty(src_class_port, 'ActivityTimeout', 'Undefined')
                elem.Direction       = 'Destination'
                elem.SamplePeriod    = '5' # Fixed
                elem.Physical        = physical
                elem                 = etree.Element(port_type_str, elem.toOrderedDict())
            elif type_ == 'A825':
                elem                 = CANPort()
                elem.Name            = 'pi'+getproperty(src, 'Name', 'poUndefined')[2:]+'_'+src_ins_name
                tmp = getproperty(src_class_port, 'ActivityTimeout', 'Undefined')
                if tmp != 'Undefined':
                    elem.ActivityTimeout = tmp
                else:
                    elem.ActivityTimeout = str(int(getproperty(src_class_port, 'RefreshPeriod', '0')) * 3)                
                elem.CANMessageProtocolType = getproperty(src_class_port, 'CANMessageProtocolType', 'Undefined')
                elem.Direction       = 'Destination'
                elem.MessageID       = getproperty(src, 'MessageID', 'Undefined')
                elem.SamplePeriod    = '5'
                elem.Physical        = physical
                elem                 = etree.Element(port_type_str, elem.toOrderedDict())
            
            elif type_ == 'Analog':
                elem                 = AnalogPort()
                elem.Name            = 'pi'+getproperty(src, 'Name', 'poUndefined')[2:]+'_'+src_ins_name
                                
                elem.RIUTemplate     = getproperty(src_class_port, 'RIUTemplate', 'Undefined')
                elem.Direction       = 'Destination'
                elem.UDC             = getproperty(src_class_port, 'UDC', 'Undefined')
                elem.SamplePeriod    = '5'
                elem.Physical        = physical
                elem                 = etree.Element(port_type_str, elem.toOrderedDict())

            sub_elem         = Dataflow_Ref()
            sub_elem.SrcName = src_ins_name + '.' + getproperty(src, 'Name') # Name Construct
            sub_elem.SrcGuid = getproperty(src, 'Guid')
            sub_elem         = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

            elem.append(sub_elem)
            retval.append(elem)
        # ! build A429/RS422 & A825/Analog elemes
        return retval

    def create_hfsamplingport(self, linked_ports):
        # _a664_side_ports < [src, [(physical_name, dst)]] >
        hfxps = []
        # build HFSamplingPort elems
        COUNT = 0
        for src, _ in linked_ports:
            try:
                src_ins_name = RULE.rule1_app_name(src.getroottree())
                src_class_port = AUNT.getclassdef(src)
                if src_class_port is None:
                    continue

                elem = A653TypePort()
                COUNT += 1
                elem.Name = 'HFS' + str(COUNT) + '_I_' + RULE.getproperty(src, 'Name', 'Undefined')
                tmp = RULE.getproperty(src_class_port, 'ActivityTimeout', 'Undefined')
                if tmp != 'Undefined':
                    elem.ActivityTimeout = tmp
                else:
                    elem.ActivityTimeout = str(int(RULE.getproperty(src_class_port, 'RefreshPeriod', '0')) * 3)
                # elem.ActivityTimeout = RULE.getproperty(src_class_port, 'ActivityTimeout', 'Undefined')
                elem.Direction = 'Destination'
                elem.MessageSize = RULE.getproperty(src_class_port, 'MessageSize', 'Undefined')
                elem.Networks = RULE.getproperty(src_class_port, 'Networks', 'Undefined')
                # elem.PathName = UD ### (问题2018-02-23-1) 未定
                elem.PathName = "VLPath" + str(random.randint(1,100))
                elem.SamplePeriod = '5' ### (问题2018-02-23-1) 未定

                elem = etree.Element('HFSamplingPort', elem.toOrderedDict())

                sub_elem = Dataflow_Ref()
                sub_elem.SrcName = src_ins_name + '.' + RULE.getproperty(src, 'Name', 'Undefined')
                sub_elem.SrcGuid = RULE.getproperty(src, 'Guid', 'Undefined')
                sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

                elem.append(sub_elem)
                hfxps.append(elem)
            except:
                continue
        return hfxps

        

    def get_only_child(self, _src_port):
        # channel to channel message
        childs = [x for x in _src_port]
        if len(childs) != 1:
            printtrace(Error.notonlychildinport, _src_port)
            return None
        return first(childs)


    def create_self_gateway_ref(self, src_ports):
        # construct Gateway_Ref elems
        retval = []
        for p in src_ports:
            elem = self.gateway_ref_dict.get(p, None)
            if elem is None:
                continue
            gwrf = Gateway_Ref()
            gwrf.SrcName = self.FILE_NAME[:self.FILE_NAME.find('.')] + '.' + getproperty(elem, 'Name', 'Undefined')
            gwrf.SrcGuid = getproperty(elem, 'Guid', 'Undefined')
            gwrf = etree.Element('Gateway_Ref', gwrf.toOrderedDict())
            retval.append(gwrf)
        return retval


    def create_merged_HFXXPort(self, merge_ports, *, type_):
        """
        create HFXXPorts from merged ports
        """
        ports = [first(x) for x in merge_ports]
        # for port in ports:
        #     if port.attrib["Name"] == "po825_1_CPSM_1":
        #         print("traced")
        messages = [self.get_only_child(x) for x in ports]
        if None in messages:
            return None
        
        # --- (Rule 1) ---
        src = first(ports)
        src_classdef = AUNT.getclassdef(src)
        if src_classdef is None:
            return None
        
        tags = [first(second(x)).tag for x in merge_ports ]

        # Sampling Port    Hosted Application Hosted Function
        if first(tags) in ['A653SamplingPort', 'HFSamplingPort']: # This is awkward
            hfxp               = HFSPort() # or HFQueuing Port
            hfxp.Direction     = getproperty(src_classdef, 'Direction', 'Undefined')
            hfxp.Networks      = "Both" # (Issue: 2018-02-17-2)
            hfxp.RefreshPeriod = getproperty(src_classdef, 'RefreshPeriod', 'Undefined')
            if hfxp.RefreshPeriod == "0":
                hfxp.RefreshPeriod = "60"
            #hfxp.MessageSize  # assigned later , same as its child's MessageSize
            hfxp.Name          = 'HFS?_O_' + RULE.rule1_app_name(src.getroottree()) + '_A664_' + getproperty(src, 'Name', 'Undefined') + '_Port' # (Issue: 2018-03-04-1)
            hfxp_elem = etree.Element('HFSamplingPort', hfxp.toOrderedDict())
        # Queuing Port       Hosted Application Hosted Function
        elif first(tags) in ['A653QueuingPort', 'HFQueuingPort']:
            hfxp               = HFQPort() # or HFQueuing Port
            hfxp.Direction     = getproperty(src_classdef, 'Direction', 'Undefined')
            hfxp.Networks      = "Both" # (Issue: 2018-02-17-2)
            hfxp.RefreshPeriod = getproperty(src_classdef, 'RefreshPeriod', 'Undefined')
            if hfxp.RefreshPeriod == "0":
                hfxp.RefreshPeriod = "60"
            hfxp.Name          = 'HFQ?_O_' + RULE.rule1_app_name(src.getroottree()) + '_A664_' + getproperty(src, 'Name', 'Undefined') + '_Port' # (Issue: 2018-03-04-1)
            hfxp.QueueLength   = '2' # (Issue: 2018-03-04-2)
            hfxp_elem = etree.Element('HFQueuingPort', hfxp.toOrderedDict())
        else:
            printtrace('[Error Level 0] Invalid element type - {}'.format(first(tags)), first(first(second(merge_ports))))
            return None
        #!--- (Rule 1) ---

        # --- (Rule 3...8) ---
        DSs_iter = iter(self.create_DS(x, type_=type_) for x in messages)
        DSs = list(itertools.chain.from_iterable(DSs_iter))
        #!--- (Rule 2...8) ---

        # --- (Rule 10) ---
        # construct FSS~
        DSs = self.insert_FSS_between(DSs)
        # --- (Rule 10) ---
        # --- (Rule 2) ---
        if type_ == 'A429':
            prototype_attrib = 'A429ProtocolType'
        elif type_ == 'A825':
            prototype_attrib = 'CANMessageProtocolType'
        elif type_ == 'Analog':
            prototype_attrib = 'Undefined'
        elif type_ == 'RS422':
            prototype_attrib = 'RS422ProtocolType'
        else:
            raise Exception('Undefined type!')

        vlid, subvlid = self.getVLinfo(messages)

        classdef = AUNT.getclassdef(first(messages))
        if classdef is None:
            return None
        a664message_elem = self.construct_a664message_internal(DSs, type_=type_,
            name=getproperty(first(messages), 'Name', 'Undefined') + '_Message',
            prototype=getproperty(classdef, prototype_attrib, 'Undefined'),
            transmission=getproperty(classdef, 'TransmissionIntervalMinimum', '99'),
            VLID=vlid,
            SubVLID=subvlid)
        
        hfxp_elem.append(a664message_elem)
        hfxp_elem.set('MessageSize', getproperty(a664message_elem, 'MessageSize', 'Undefined')) # glzhu add, 2018-11-26
        #!--- (Rule 2) ---


        gateway_refs = self.create_self_gateway_ref(ports)
        for gwrf in gateway_refs:
            hfxp_elem.append(gwrf)

        return hfxp_elem


    
    def create_HFXXPorts(self, outside_links, *, type_):
        """
        create_HFXXPort for every port
        """
        retval = [self.create_HFXXPort(src, dst_list, type_=type_) for src, dst_list in outside_links]
        retval = list(filter(lambda x: x is not None, retval))
        retval = sorted(retval, key=lambda x: getproperty(x, 'Name', 'Undefined'))
        return retval

    ###
    def create_HFXXPort(self, src, dst_list, *, type_):
        """
         ## ---- Part 2 --
            <HFSamplingPort |HFQueuingPort>[*]
                <A664Message>[1]
        """
        # --- Prerequisites
        # --------------------------------------------------------------------------------------------------------------------------- 
        # [ ** Source XML element structure ** ]                       | [** Destination XML element structure ** ]                   
        # --------------------------------------------------------------------------------------------------------------------------- 
        # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
        #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
        #           <DP>[+]                         <DP>[+]            |
        #  --------------------------------------------------------------------------------------------------------------------------- 
        #  [ ** Convert to structure below ** ]     
        #  --------------------------------------------------------------------------------------------------------------------------- 
        # <HFSamplingPort | HFQueuingPort>       <-----   Rule 1: Determined by Destination element XXSamplingPort or XXQueuingPort then copy corresponding attribs from its class definition
        #   <A664Message>[1]                     <-----   Rule 2: Each port has one and only one A664Message convert from A429Channel or RS422Message
        #     <DS>[+]                            <-----   Rule 3: Wrap each A429Word or RS422Word into a DS, just a wrapper  <---->  Rule 3.1: (Issue: 2018-02-15-1)
        #       <A429Word | RS422Word>[1]        <-----   Rule 4: Copy from A429Word or RSSWord
        #         <DP>[+]                        <-----   Rule 5: Copy from A429Word or RSSWord 's DP children
        #           <GW_Pub_Ref>[*]              <-----   Rule 6: Refering to "elem_deltas"(one src DP to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
        #         </DP>
        #         <GW_Pub_Ref>[*]                <-----   Rule 7: Refering to "elem_deltas"(one src A429Word or RS422Word to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
        #         <Copy_Ref>[1]                  <-----   Rule 8: Each A429Word or RS422Word has one and only one Copy_Ref copied then converted from its class definition
        #         ------
        #     <DS Name="FSSX">[+]                <-----   Rule 10: FSS generation rules
        
        # Rule 11: RS422 Port Merge To One if they has DP send to same destination port.
        # ---------------------------------------------------------------------------------------------------------------
        #  HF_BEIDOU.xml                    |                  HF_IDU1.xml | HF_IDU2.xml | HF_IDU3.xml ...
        # ---------------------------------------------------------------------------------------------------------------
        #  <RS422Port>                                         <HFQueuingPort>
        #     <RS422Message>                                     <RP>
        #         <RS422Word>               ------------------     <Pub_Ref>
        #              <DP>     <-----------|                    </>
        #         </>                                            <RP>
        #     </>                            ------------------    <Pub_Ref>
        #   </>                              |                   </>
        #  <RS422Port>                       |                 </>
        #     <RS422Message>                 |   
        #         <RS422Word>                |
        #             <DP>     <-------------|
        #         </>
        #     </>
        #   </>

        try:
            src_port_channel_message = self.get_only_child(src)
            if src_port_channel_message is None:
                return None


            # --- (Rule 1) ---
            tags = [d.tag for d in dst_list]
            classdef = AUNT.getclassdef(src)
            if classdef is None:
                return None
            # Sampling Port    Hosted Application Hosted Function
            if first(tags) in ['A653SamplingPort', 'HFSamplingPort']: # This is awkward
                hfxp      = HFSPort() # or HFQueuing Port
                hfxp.Name = 'HFS?_O_' + RULE.rule1_app_name(src.getroottree()) + '_A664_' + getproperty(src_port_channel_message, 'Name', 'Undefined') + '_Port' # (Issue: 2018-02-13)
                hfxp_elem = etree.Element('HFSamplingPort', hfxp.toOrderedDict())
            # Queuing Port       Hosted Application Hosted Function
            elif first(tags) in ['A653QueuingPort', 'HFQueuingPort']:
                hfxp               = HFQPort() # or HFQueuing Port
                hfxp.QueueLength   = '2' # (Issue: 2018-03-04-2)
                hfxp.Name = 'HFQ?_O_' + RULE.rule1_app_name(src.getroottree()) + '_A664_' + getproperty(src_port_channel_message, 'Name', 'Undefined') + '_Port'
                hfxp_elem = etree.Element('HFQueuingPort', hfxp.toOrderedDict())
            else:
                raise Exception('Undefined')

            if "OA_Msg_500" in hfxp.Name:
                print("yeah")
            # both settings
            hfxp_elem.set('Direction', getproperty(classdef, 'Direction', 'Undefined'))
            hfxp_elem.set('Networks', 'Both')
            hfxp_elem.set('RefreshPeriod', getproperty(classdef, 'RefreshPeriod', 'Undefined'))
            if hfxp_elem.get('RefreshPeriod') == "0":
                hfxp_elem.set('RefreshPeriod', "60")
            #!--- (Rule 1) ---
            
            # --- (Rule 2...8) ---
            a664message_elem = self.create_a664message(src_port_channel_message, type_=type_) # one Port only got one a664message
            if a664message_elem is None:
                return None
            hfxp_elem.append(a664message_elem)
            hfxp_elem.set('MessageSize', getproperty(a664message_elem, 'MessageSize', 'Undefined')) #hfxp.MessageSize
            #!--- (Rule 2...8) ---

            # create gateway_ref in ports
            gateway_refs = self.create_self_gateway_ref([src])
            hfxp_elem.append(first(gateway_refs))
        except KeyError as err:
            print('[Error] Rules not applied to source {}'.format(src.get('Guid')))
            print(err)
            return etree.Element('CorruptPort', {"Name": src.get('Name')})

        return hfxp_elem

    # --- (Rule 2) ---
    def create_a664message(self, src_port_channel, *, type_):
        """
         ## ---- Part 2 --
            <A664Message>[1]
                <DS>[+]
        """
        #TODO: debug delete later

        classdef = AUNT.getclassdef(src_port_channel)
        if classdef is None:
            return None

        # --- (Rule 3...8) ---
        DSs = self.create_DS(src_port_channel, type_=type_)
        if DSs is None:
            return None
        if len(DSs) == 0:
            printtrace('[Error Level 5] no DS was generated - ', src_port_channel)
            return None

        # --- (Rule 10) ---
        # construct FSS~
        DSs = self.insert_FSS_between(DSs)
        # --- (Rule 10) ---

        # --- (Rule 2) ---
        if type_ == 'A429':
            prototype_attrib = 'A429ProtocolType'
        elif type_ == 'A825':
            prototype_attrib = 'CANMessageProtocolType'
        elif type_ == 'Analog':
            prototype_attrib = 'Undefined'
        elif type_ == 'RS422':
            prototype_attrib = 'RS422ProtocolType'
        else:
            raise Exception('Undefined type!')

    
        vlid, subvlid = self.getVLinfo(src_port_channel)



        a664meesage_elem = self.construct_a664message_internal(DSs, type_=type_,
            name=getproperty(src_port_channel, 'Name', 'Undefined') + '_Message',
            prototype=getproperty(classdef, prototype_attrib, 'Undefined'),
            transmission=getproperty(classdef, 'TransmissionIntervalMinimum', '88'),
            VLID=vlid,
            SubVLID=subvlid)
        #!--- (Rule 2) ---

        # calculate MessagePad for RS422
        if type_ == 'RS422':
            message_pad = 0
            dss = [ds for ds in a664meesage_elem.iterchildren('DS') if getproperty(ds, 'DsDataProtocolType', 'Undefined') == 'Parametric data']
            for ds in dss:
                rs422word = self.get_only_child(ds)
                if rs422word is None:
                    continue
                if rs422word.tag != 'RS422Word':
                    printtrace('[Error Level 4] only child of <DS> is not <RS422Word> - ', rs422word)
                message_pad += 8 * int(getproperty(ds, 'DataSetSize', '0')) - int(getproperty(rs422word, 'RS422WordSize', '0'))
            a664meesage_elem.set('MessagePad', str(message_pad))

        return a664meesage_elem

    def getVLinfo(self, src_port_channel):
        #TODO: NOT DEFINED FOR C919
        if INPUT_TYPE[:1] != "BP":
            return 'Undefined', 'Undefined'
        # VL_GUID_DICT = GLOB.var.VL_GUID_DICT
        # if isinstance(src_port_channel, list):
        #     guid = [RULE.rule7_1_port_parent(x).get('Guid') for x in src_port_channel if RULE.rule7_1_port_parent(x).get('Guid')  in VL_GUID_DICT]
        #     if len(guid) > 1:
        #         print("len(guid) > 1:")
        #         print(guid)
        #         print([RULE.rule7_1_port_parent(x).get('Guid') for x in src_port_channel])                
        #         guid = first(guid)
        #         # raise Exception('Undefined')
        #     elif len(guid) == 1:
        #         guid = first(guid)
        #     else:
        #         print("[ERR-]: 以下 Port_Guid 没有找到任何对应 Guid 在VirtualLinks下")
        #         print([RULE.rule7_1_port_parent(x).get('Guid') for x in src_port_channel])
        #         print('ooops')

        # else:
        #     guid = RULE.rule7_1_port_parent(src_port_channel).get('Guid')
           

        # if not guid or guid not in VL_GUID_DICT:
        #     if isinstance(guid, list):
        #         print("[ERR-]: 以下 Port_Guid 没有找到任何对应 Guid 在VirtualLinks下")
        #         print([RULE.rule7_1_port_parent(x).get('Guid') for x in src_port_channel])
        #         print('ooops')
        #     elif not guid:
        #         print("[ERR-]: 以下 Port 没有GUID属性")
        #         print(src_port_channel)
        #         print('ooops')
        #     elif guid not in VL_GUID_DICT:
        #         print("[ERR-]: 以下 Port Guid 不在VirtualLinks下")
        #         print(RULE.rule7_1_port_parent(src_port_channel).get('Guid'))
        #         print('ooops')

        #     # tmp = str(random.randint(10000,12572))
        #     # return tmp, '0'
        #     return 'Undefined', 'Undefined'
        # vl_elem = VL_GUID_DICT[guid].getparent()
        # name = vl_elem.getparent().get('Name')
        # vlid = int(name[name.find('VL')+2:])
        # subvlid = int(vl_elem.get('SubVLID'))
        # return vlid, subvlid

    def construct_a664message_internal(self, _DS_list, *, type_, name, prototype, transmission, VLID, SubVLID):
        """
        construct a664message element from arguments
        """
        DSs = _DS_list

        a664message = A664Message()
        a664message.Name            = name
        a664message.EdeEnable       = 'True'
        a664message.MessageOverhead = '32'
        a664message.MessagePad      = '0'
        a664message.VLID            = str(VLID)
        a664message.SubVLID         = str(SubVLID)
        a664message.RequiredSubVLID = str(SubVLID)
        #a664message.MessageSize  # calculate later



        if type_ == 'A429':
            if prototype == 'Standard Compliant':
                prototype = 'Parametric data'
            elif prototype == 'Block-Oriented':
                prototype = 'A429 Block'
        elif type_ in ['A825', 'Analog']:
            prototype = 'Parametric data'
        elif type_ == 'RS422':
            if prototype == 'Standard Compliant':
                prototype = 'Parametric data'
            elif prototype == 'Block-Oriented':
                prototype = UD # (Issue: 2018-02-17-2)
        else:
            raise Exception('Undefined')

        a664message.MsgDataProtocolType         = prototype
        a664message.TransmissionIntervalMinimum = transmission

        a664meesage_elem = etree.Element('A664Message', a664message.toOrderedDict())
        
        # Fill in orderd ByteOffsetFSF fields
        ByteOffsetFSF = 0
        for i, ds in enumerate(DSs):
            if type_ in ['A429', 'Analog']: 
                ds.set('ByteOffsetWithinMsg', str((i+1) * 4)) # (Issue: 2018-03-01-3)
                if getproperty(ds, 'Name', 'Undefined').find('FSS') != -1:          # (Issue: 2018-03-01-8)
                    ByteOffsetFSF = int(getproperty(ds, 'ByteOffsetWithinMsg', '0'))
                else:
                    ds.set('ByteOffsetFSF', str(ByteOffsetFSF))
                    ByteOffsetFSF += 1
            elif type_ in ['A825', 'RS422']:
                if ds.get('Name').find('FSS') != -1:
                    if 0 == i:
                        ds.set('ByteOffsetWithinMsg', "4") # (Issue: 2018-03-01-3)
                    else:
                        byteoffset_value = int(getproperty(DSs[i-1], 'ByteOffsetWithinMsg', '0')) + int(getproperty(DSs[i-1], 'DataSetSize', '0'))
                        ds.set('ByteOffsetWithinMsg', str(byteoffset_value))
                    ByteOffsetFSF = int(getproperty(ds, 'ByteOffsetWithinMsg', '0'))
                else:
                    ds.set('ByteOffsetFSF', str(ByteOffsetFSF))
                    byteoffset_value = int(getproperty(DSs[i-1], 'ByteOffsetWithinMsg', '0')) + int(getproperty(DSs[i-1], 'DataSetSize', '0'))
                    ds.set('ByteOffsetWithinMsg', str(byteoffset_value))
                    ByteOffsetFSF += 1
            a664meesage_elem.append(ds)

        # last DS.ByteOffsetWithinMsg + DS.DataSetSize
        # (Issue: 2018-03-02-1)
        if ( type_ == 'A429' and len(DSs) != 0 ) or ( type_ == 'RS422' and len(DSs) != 0 ) or ( type_ == 'A825' and len(DSs) != 0 ) or ( type_ == 'Analog' and len(DSs) != 0 ):
            try:
                message_size = int(getproperty(DSs[-1], 'ByteOffsetWithinMsg', '0')) + int(getproperty(DSs[-1], 'DataSetSize', '0'))
                a664meesage_elem.set('MessageSize', str(message_size))
            except ValueError:
                a664meesage_elem.set('MessageSize', UD)
        else:
            print('--' * 10)
            print("[!!! Something Wrong: src_port_channel: {0} ]".format(name))

        return a664meesage_elem


    def insert_FSS_between(self, DSs_elems):
        """
        insert FSS DS and return a new DS element list
        """
        DSs = DSs_elems
        FSB_MAX = 4 # FSS can take at most 4 of FSB
        FSSs = [ FSS() for _ in range(math.ceil(len(DSs) / FSB_MAX)) ]
        for i, fss in enumerate(FSSs):
            fss.Name = 'FSS' + str(i + 1)
            fss.ByteOffsetFSF = '0'
            fss.DataSetSize = '4' # (Issue: 2018-03-01-3) Is this all 4 ?
            fss.DsDataProtocolType = 'A664_FSS'   
            # fss.ByteOffsetWithinMsg = # calculated and assigned later
        FSSs = list(map(lambda x: etree.Element('DS', x.toOrderedDict()), FSSs))
        
        FSBs = [ FSB() for _ in range(len(DSs)) ]
        for i, fsb in enumerate(FSBs):
            idx = (i // FSB_MAX)
            fsb_idx = i % FSB_MAX
            fsb.Name              = 'FSB' + str(i + 1)
            fsb.BitOffsetWithinDS = str((FSB_MAX - 1 - fsb_idx) * 8)# 24. 16. 8, 0  descending
            fsb.DataFormatType    = 'A664_FSB'
            fsb.ParameterSize     = '8'
        FSBs = list(map(lambda x: etree.Element('DP', x.toOrderedDict()), FSBs))

        for i, fsb in enumerate(FSBs):
            idx = (i // FSB_MAX)
            FSSs[idx].append(fsb)

        DSs_new = []
        for i, ods in enumerate(DSs):
            if i % FSB_MAX == 0:
                DSs_new.append( FSSs[i // FSB_MAX] )
            DSs_new.append(ods)
        
        return DSs_new
    
    # --- (Rule 3...8) ---
    def create_DS(self, channel_message, *, type_):
        """
        # --- Part 2 --
         <A664Message>[1]
                <DS>[+]
                    <A429Word |RS422Word>[1]
                        <DP>[+]
                            <Gw_Pub_Ref/>[*]
                        </DP>
                        <Gw_Pub_Ref/>[*]
                        <Copy_Ref/>[1]
        """
        
        #TODO: replace later
        elem_deltas = self._elem_deltas

        

        dss = []
        if type_ == 'A429':
            wordtype = 'A429Word'
        elif type_ == 'A825':
            wordtype = 'A429Word'
        elif type_ == 'Analog':
            pass
        elif type_ == 'RS422':
            wordtype = 'RS422Word'
        else:
            raise Exception()

        classdef = AUNT.getclassdef(channel_message)
        if classdef is None:
            return None
        if type_ == 'A429' and getproperty(classdef, 'A429ProtocolType') == 'Block-Oriented':
            print('[Info Level 5] "A429ProtocolType"="Block-Oriented" has met , Guid:{}'.format(getproperty(classdef, 'Guid')))
            if channel_message in elem_deltas:
                ds = DS()
                # ds.Name = UD
                ds.Name = getproperty(channel_message, 'Name', 'Undefined')
                ds.DsDataProtocolType = 'Parametric data' # (Issue: 2018-03-01-5)
                ds.DataSetSize = '892'
                ds =  etree.Element('DS', ds.toOrderedDict())

                for i, x in enumerate(zip(['PAD', 'LENGTH', 'BLOCK'], ['PAD', 'UINT', 'BLK'], ['16', '16', '7104'])):
                    dp = DP()
                    dp.Name = first(x)
                    dp.DataFormatType = second(x)
                    dp.ParameterSize = third(x) #add ParameterSize
                    dp.BitOffsetWithinDS = str(16 * i)
                    dp.TransmissionIntervalMinimum = getproperty(classdef, 'TransmissionIntervalMinimum', 'Undefined')
                    dp = etree.Element('DP', dp.toOrderedDict())
                    ds.append(dp)

                rgw_gw_pub_ref_name_set = set() # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                for dst_pub_ref in elem_deltas.get(channel_message, []):
                    # gw_pub_ref
                    gw_pub_ref = Gw_Pub_Ref()
                    gw_pub_ref.DestName = RULE.rule1_app_name(dst_pub_ref.getroottree()) + '.' + getproperty(dst_pub_ref.getparent(), 'Name', 'Undefined')
                    gw_pub_ref.DestGuid = getproperty(dst_pub_ref.getparent(), 'Guid', 'Undefined')

                    # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                    pub_ref_srcguid = dst_pub_ref.attrib['SrcGuid']
                    src_app_name = RULE.rule1_app_name(dst_pub_ref.getroottree())
                    rp_guid = gw_pub_ref.DestGuid
                    #if pub_ref_srcguid in self.rgw_gw_pub_ref_guid_set or (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                    if src_app_name in rgw_gw_pub_ref_name_set or (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                        continue
                    rgw_gw_pub_ref_name_set.add(src_app_name)
                    self._all_rgw_rp_gw_pub_ref_guid_set.add((rp_guid, pub_ref_srcguid))
                    #! (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message

                    gw_pub_ref = etree.Element('Gw_Pub_Ref', gw_pub_ref.toOrderedDict())
                    ds.append(gw_pub_ref)

                # --- Rule 8 ---
                # copy_ref
                copy_ref = Copy_Ref()
                copy_ref.SrcName = RULE.rule1_app_name(channel_message.getroottree()) + '.' + getproperty(channel_message, 'Name', 'Undefined')
                copy_ref.SrcGuid = getproperty(channel_message, 'Guid', 'Undefined')
                copy_ref = etree.Element('Copy_Ref', copy_ref.toOrderedDict())
                ds.append(copy_ref)
                #! --- Rule 8 ---
                dss.append(ds)
            return dss

        if type_ == 'A825' and classdef[0].tag == "DP":
            print('[Info Level 5] "CANMessage without A429Word" has met , Guid:{}'.format(getproperty(classdef, 'Guid')))
            
            ds = DS()

            ds.Name = getproperty(channel_message, 'Name', 'Undefined')
            ds.DsDataProtocolType = 'Parametric data'           
        
            ds.DataSetSize = str(math.ceil(int(getproperty(classdef, 'MessageSize', '0'))/4) * 4)
            ds = etree.Element('DS', ds.toOrderedDict())

            for dp in channel_message.iterchildren('DP'):
                if dp in elem_deltas:
                    dp_def = AUNT.getclassdef(dp)
                    rgw_dp = copy.deepcopy(dp_def)
                    self.remove_guid_recursive(rgw_dp)
                    self.set_guid_recursive(rgw_dp)
                    if not isinstance(rgw_dp, etree._Element) : #TODO: fix later
                        continue
                    ds.append(rgw_dp)

                    # --- Rule 6 ---
                    for dst_pub_ref in elem_deltas[dp]:
                        # gw_pub_ref
                        gw_pub_ref          = Gw_Pub_Ref()
                        gw_pub_ref.DestName = RULE.rule1_app_name(dst_pub_ref.getroottree()) + '.' + getproperty(dst_pub_ref.getparent(), 'Name', 'Undefined')
                        gw_pub_ref.DestGuid = getproperty(dst_pub_ref.getparent(), 'Guid', 'Undefined')
                        gw_pub_ref          = etree.Element('Gw_Pub_Ref', gw_pub_ref.toOrderedDict())
                        rgw_dp.append(gw_pub_ref)
                    #!--- Rule 6 ---

                    # copy_ref
                    copy_ref = Copy_Ref()
                    copy_ref.SrcName = RULE.rule1_app_name(channel_message.getroottree()) + '.' + getproperty(channel_message, 'Name', 'Undefined')+ '.' + getproperty(dp, 'Name', 'Undefined')
                    copy_ref.SrcGuid = getproperty(dp, 'Guid', 'Undefined')
                    copy_ref = etree.Element('Copy_Ref', copy_ref.toOrderedDict())
                    rgw_dp.append(copy_ref)
            
            dss.append(ds)
            return dss 

        if type_ == 'Analog' and getproperty(classdef, 'PublishedLatency', 'Undefined') != 'Undefined':
            print('[Info Level 5] "AnalogDiscreteParameter" has met , Guid:{}'.format(getproperty(classdef, 'Guid')))
            
            ds = DS()

            ds.Name = getproperty(channel_message, 'Name', 'Undefined')
            ds.DsDataProtocolType = 'Parametric data'           
        
            ds.DataSetSize = '4'
            ds = etree.Element('DS', ds.toOrderedDict())

            for dp in channel_message.iterchildren('DP'):
                dp_def = AUNT.getclassdef(dp)
                rgw_dp = copy.deepcopy(dp_def)
                self.remove_guid_recursive(rgw_dp)
                self.set_guid_recursive(rgw_dp)
                if not isinstance(rgw_dp, etree._Element) : #TODO: fix later
                    continue
                ds.append(rgw_dp)
                if dp in elem_deltas:

                    rgw_gw_pub_ref_name_set = set() # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message                
                    # --- Rule 6 ---
                    for dst_pub_ref in elem_deltas[dp]:
                        # gw_pub_ref
                        gw_pub_ref          = Gw_Pub_Ref()
                        gw_pub_ref.DestName = RULE.rule1_app_name(dst_pub_ref.getroottree()) + '.' + getproperty(dst_pub_ref.getparent(), 'Name', 'Undefined')
                        gw_pub_ref.DestGuid = getproperty(dst_pub_ref.getparent(), 'Guid', 'Undefined')

                        # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                        pub_ref_srcguid = dst_pub_ref.attrib['SrcGuid']
                        src_app_name = RULE.rule1_app_name(dst_pub_ref.getroottree())
                        rp_guid = gw_pub_ref.DestGuid
                        #if pub_ref_srcguid in self.rgw_gw_pub_ref_guid_set or (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                        if src_app_name in rgw_gw_pub_ref_name_set or (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                            continue
                        rgw_gw_pub_ref_name_set.add(src_app_name)
                        self._all_rgw_rp_gw_pub_ref_guid_set.add((rp_guid, pub_ref_srcguid))
                        #! (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message

                        gw_pub_ref          = etree.Element('Gw_Pub_Ref', gw_pub_ref.toOrderedDict())
                        rgw_dp.append(gw_pub_ref)
                    #!--- Rule 6 ---

                    copy_ref = Copy_Ref()
                    copy_ref.SrcName = RULE.rule1_app_name(channel_message.getroottree()) + '.' + getproperty(channel_message, 'Name', 'Undefined')+ '.' + getproperty(dp, 'Name', 'Undefined')
                    copy_ref.SrcGuid = getproperty(dp, 'Guid', 'Undefined')
                    copy_ref = etree.Element('Copy_Ref', copy_ref.toOrderedDict())
                    rgw_dp.append(copy_ref)
                       
            dss.append(ds)
            return dss 

        # --- (Rule 3...8) ---
        for word in channel_message.iterchildren(wordtype):
            # --- (Rule 3) ---
            ds = DS()

            ds.Name = getproperty(word, 'Name', 'Undefined')
            ds.DsDataProtocolType = 'Parametric data' # (Issue: 2018-03-01-5)

            classdef = AUNT.getclassdef(word)
            if classdef is None:
                continue
            
            if wordtype == 'A429Word': #TODO: (Issue: 2018-03-01-3)
                ds.DataSetSize = "4"
            elif wordtype == 'RS422Word':
                ds.DataSetSize = str(math.ceil(int(getproperty(classdef, 'RS422WordSize', '0')) /32) * 4)
            
            ds = etree.Element('DS', ds.toOrderedDict())
            #!--- (Rule 3) ---

            # --- Rule 3.1 (Issue: 2018-02-15-1) <DS> that has no <Gw_Pub_Ref> in <Word> neither any of <DP> field will be skipped.
            at_least_one = (word in elem_deltas) or (None != next((dp for dp in word if dp in elem_deltas), None))
            if not at_least_one:
                continue
            else:
                # raise Exception('Hey')
                pass
            #!--- Rule 3.1 --

            # --- (Rule 4) ---
            if type_ == 'A429':
                rgw_word  = A429Word()
            elif type_ == 'A825':
                rgw_word  = A429Word()
            elif type_ == 'RS422':
                rgw_word  = RS422Word()
                rgw_word.RS422WordID   = getproperty(classdef, 'RS422WordID', 'Undefined')
                rgw_word.RS422WordSize = getproperty(classdef, 'RS422WordSize', 'Undefined')

            rgw_word.Name              = getproperty(word, 'Name', 'Undefined')
            rgw_word.BitOffsetWithinDS = '0' # (Issue: 2018-03-01-4)
            rgw_word      = etree.Element(wordtype, rgw_word.toOrderedDict())
            ds.append(rgw_word)
            #!--- (Rule 4) ---

            
            # --- Rule 5 ---
            for dp in word:
                dp_def = AUNT.getclassdef(dp)
                rgw_dp = copy.deepcopy(dp_def)
                self.remove_guid_recursive(rgw_dp)
                self.set_guid_recursive(rgw_dp)
                if not isinstance(rgw_dp, etree._Element) : #TODO: fix later
                    continue
                rgw_word.append(rgw_dp)
                if dp in elem_deltas:
                    # --- Rule 6 ---
                    rgw_gw_pub_ref_name_set = set() # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                    for dst_pub_ref in elem_deltas[dp]:
                        # gw_pub_ref
                        gw_pub_ref          = Gw_Pub_Ref()
                        gw_pub_ref.DestName = RULE.rule1_app_name(dst_pub_ref.getroottree()) + '.' + getproperty(dst_pub_ref.getparent(), 'Name', 'Undefined')
                        gw_pub_ref.DestGuid = getproperty(dst_pub_ref.getparent(), 'Guid', 'Undefined')

                        if type_ == 'A429':
                            # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                            pub_ref_srcguid = dst_pub_ref.attrib['SrcGuid']
                            src_app_name =  RULE.rule1_app_name(dst_pub_ref.getroottree())
                            rp_guid = gw_pub_ref.DestGuid
                            # if pub_ref_srcguid in self.rgw_gw_pub_ref_guid_set or \
                            #     (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                            if src_app_name in rgw_gw_pub_ref_name_set or  (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                                continue
                            rgw_gw_pub_ref_name_set.add(src_app_name)
                            self._all_rgw_rp_gw_pub_ref_guid_set.add((rp_guid, pub_ref_srcguid))
                            #! (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                        gw_pub_ref          = etree.Element('Gw_Pub_Ref', gw_pub_ref.toOrderedDict())
                        rgw_dp.append(gw_pub_ref)
                    #!--- Rule 6 ---
            #!--- Rule 5 ---

            # --- Rule 7 ---
            if word in elem_deltas:
                at_least_one = True
                rgw_gw_pub_ref_name_set = set() # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                for dst_pub_ref in elem_deltas[word]:
                    # gw_pub_ref
                    gw_pub_ref = Gw_Pub_Ref()
                    gw_pub_ref.DestName = RULE.rule1_app_name(dst_pub_ref.getroottree()) + '.' + getproperty(dst_pub_ref.getparent(), 'Name', 'Undefined')
                    gw_pub_ref.DestGuid = getproperty(dst_pub_ref.getparent(), 'Guid', 'Undefined')
                    
                    if type_ == 'A429':
                        # (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                        pub_ref_srcguid = dst_pub_ref.attrib['SrcGuid']
                        src_app_name = RULE.rule1_app_name(dst_pub_ref.getroottree())
                        rp_guid = gw_pub_ref.DestGuid
                        # if pub_ref_srcguid in self.rgw_gw_pub_ref_guid_set or \
                        #     (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                        if src_app_name in rgw_gw_pub_ref_name_set or  (rp_guid, pub_ref_srcguid) in self._all_rgw_rp_gw_pub_ref_guid_set:
                            continue
                        rgw_gw_pub_ref_name_set.add(src_app_name)
                        self._all_rgw_rp_gw_pub_ref_guid_set.add((rp_guid, pub_ref_srcguid))
                        #! (2018-11-27)  Fix bug rgw rdiu path gw_pub_ref duplicate, different name but same message
                    gw_pub_ref = etree.Element('Gw_Pub_Ref', gw_pub_ref.toOrderedDict())
                    rgw_word.append(gw_pub_ref)
            #!--- Rule 7 ---

            
            
            # --- Rule 8 ---
            # copy_ref
            copy_ref = Copy_Ref()
            copy_ref.SrcName = RULE.rule1_app_name(word.getroottree()) + '.' + getproperty(channel_message, 'Name', 'Undefined') + '.' + getproperty(word, 'Name', 'Undefined')
            copy_ref.SrcGuid = getproperty(word, 'Guid', 'Undefined')
            copy_ref = etree.Element('Copy_Ref', copy_ref.toOrderedDict())
            rgw_word.append(copy_ref)
            #! --- Rule 8 ---

            dss.append(ds)

        return dss


    def remove_guid_recursive(self, elem):
        if elem is None:
            return
        elem.set('Guid', UD)
        for x in elem:
            self.remove_guid_recursive(x)
    
    def set_guid_recursive(self, elem):
        if elem is None:
            return
        elem.set('Guid', 'a'+str(uuid.uuid4())+'a')
        for x in elem:
            self.set_guid_recursive(x)

    def generate_RGW_IN(self, _rdiu_name, _ipaddress , _dst_ins_files, *, type_):
        """
        """

        self.clear_buffer()
        if type_ not in ['A429', 'A825', 'Analog', 'RS422']:
            raise Exception('Undefined')
        
        RDIU_NAME = _rdiu_name
        PORT_TYPE = type_

        self.FILE_NAME = 'RGW{0}_{1}_In.xml'.format(re.search('\d+$', RDIU_NAME).group(), PORT_TYPE)
        print("[Info * Begin Write to file]: ", self.FILE_NAME)
        
        # Structure of RGW file as follow
        """
        ## ---- Root --
        <RemoteGateway>[1]

            ## ---- Part 1 --
            <A429Port |RS422Port>[+]
                <Dataflow_Ref/>[1]

            ## ---- Part 2 --
            <HFSamplingPort |HFQueuingPort>[*]
                <A664Message>[1]
                    <DS>[+]
                        <A429Word |RS422Word>[1]
                            <DP>[+]
                                <Gw_Pub_Ref/>[*]
                            </DP>
                            <Gw_Pub_Ref/>[*]
                            <Copy_Ref/>[1]
        """


        # --- Prerequisites
        # trace back receive point RP/Pub_Ref to sending point DP|A429Word
        # return {src_port, [dst_port]} , {src_elem, [dst_pub_ref_elem]}
        port_deltas, elem_deltas = self.getdeltas(_dst_ins_files, type_=PORT_TYPE)

        

        # [(src_port, [dst_port])]
        linked_ports = self.get_linked_src_ports(port_deltas, RDIU_NAME)
        src_set = set(first(x) for x in linked_ports)
        # filter unlinked port_deltas
        port_deltas = dict((x, y) for x, y in port_deltas.items() if x in src_set)
        if len(linked_ports) == 0:
            print('[Info] No linked ports has found . Returning')
            return

        # --- Build XML tree from root
        
        root = self.create_RemoteGateway(type_=PORT_TYPE,
                rdiu_name=RDIU_NAME,
                rdiu_ipaddress=_ipaddress)
        
        # --- Part 1 ---
        src_ports_elems = self.create_src_ports(linked_ports, type_=PORT_TYPE)
        for e in sorted(src_ports_elems, key=lambda x: getproperty(x, 'Name')): 
            root.append(e)
        #!--- Part 1 ---

        
        # --- Self.Port Gateway_Ref Prerequirites 1 ---
        self.gateway_ref_dict = dict()
        for i, src_elem in enumerate(src_ports_elems):
            self.gateway_ref_dict[first(linked_ports[i])] = src_elem
        # ------------
        
        elem_deltas_new = elem_deltas
        self._elem_deltas = elem_deltas_new



        # (Issue: 2018-02-18-1) Prerequisites for Rule 11 (for RS422 only)
        # Delete ports that should be merged
        def getconfluences(port_deltas):
            """
            port_deltas : [src, [dst_list]]
            port_confluence : [[merged_src_list]]
            """
            port_confluence = dict()
            for src, dst_list in port_deltas.items():
                for dst in dst_list:
                    if dst not in port_confluence:
                        port_confluence[dst] = {src}
                    else:
                        port_confluence[dst].add(src)
            port_confluence = set(frozenset(y) for _, y in port_confluence.items() if len(y) > 1) # 1 to many is inposed
            return [list(x) for x in port_confluence]

        def aggregateports(port_deltas):
            """
            returns [[merged_dports]]
            """
            aggregate_sets = []

            port_confluence = {}
            for src, dst_list in port_deltas.items():
                for dst in dst_list:
                    if dst not in port_confluence:
                        port_confluence[dst] = {src}
                    else:
                        port_confluence[dst].add(src)
            #!for confluence
            for dst, src_list in port_confluence.items():
                src_set = set(src_list)
                alone = True
                for agg_set in aggregate_sets:
                    if len(agg_set & src_set) > 0:
                        agg_set.update(src_set)
                        alone = False
                #!for
                if alone:
                    aggregate_sets.append(src_set)
                #!if
            #!for
            ret_list = [list(x) for x in aggregate_sets if len(x) > 1]
            return ret_list
                


                
        def merged_ports(linked_ports, confluence):
            """
            returns filtered linked_ports and merge_ports_list 
            """
            # transform linked_ports
            # [(src, physical, [dst_list])]
            linked_ports_dict = dict((src, dsts) for src, dsts in linked_ports)

            merge_port_lists = []
            for src_list in confluence:
                merge = [(src, linked_ports_dict[src]) for src in src_list if src in linked_ports_dict]
                merge_port_lists.append(merge)
            # filter 1 to 1 list
            merge_port_lists = list(filter(lambda x: len(x) > 1, merge_port_lists))

            # filter linked_ports
            for merge_ports in merge_port_lists:
                for port in merge_ports:
                    src = port[0]
                    if src in linked_ports_dict:
                        del linked_ports_dict[src]
            # transform back
            linked_ports = [(src, dsts) for src, dsts in linked_ports_dict.items()]
            return linked_ports, merge_port_lists
 
        # # merge confluence ports
        # if type_ == "A429":
        #     confluence_origin = getconfluences(port_deltas)
        #     confluence_new = aggregateports(port_deltas)

        #     confluence_origin = set([frozenset(src_list) for src_list in confluence_origin])
        #     confluence_new = set([frozenset(src_list) for src_list in confluence_new])

        if type_ in ["A429", "RS422"]:
            # confluence = getconfluences(port_deltas)
            merge_port_lists = []
        elif type_ in ["A825", "Analog"]:
            confluence = aggregateports(port_deltas)
            linked_ports, merge_port_lists = merged_ports(linked_ports, confluence)

        hfxxports = [self.create_merged_HFXXPort(x, type_=PORT_TYPE) for x in merge_port_lists]
        hfxxports = list(filter(lambda x: x is not None, hfxxports))
        # -------
        # --- Part 2 ---
        hfxxports = hfxxports + self.create_HFXXPorts(linked_ports, type_=PORT_TYPE)
        # hfxxports = self.create_HFXXPorts(linked_ports, type_=PORT_TYPE)


        # --- (Issue: 2018-02-13) modify name --- 
        HFS_COUNT = 0 
        HFQ_COUNT = 0
        for port in hfxxports:
            name = getproperty(port, 'Name', 'Undefined')
            type_ = name[:name.find('?')]
            if type_ == 'HFS':
                HFS_COUNT += 1
                port.set('Name', name.replace('?', str(HFS_COUNT), 1))
            elif type_ == 'HFQ':
                HFQ_COUNT += 1
                port.set('Name', name.replace('?', str(HFQ_COUNT), 1))

        for p in sorted(hfxxports, key=lambda x: getproperty(x, 'Name', 'Undefined')):
            root.append(p)

        #!--- Part 2 ---

        # insert Gw_Pub_Ref to refill ICD
        all_gw_pub_refs = root.xpath(".//Gw_Pub_Ref")
        rgw_port_dst_port_pair_list = {}
        for gw_pub_ref in all_gw_pub_refs:
            rgw_port = RULE.rule7_1_port_parent(gw_pub_ref)
            rgw_port.base = self.FILE_NAME[0:self.FILE_NAME.find('.')] 
            dest_guid = gw_pub_ref.attrib["DestGuid"]
            dest_elem = AUNT.getelem(dest_guid)
            dest_port = RULE.rule7_1_port_parent(dest_elem)
            if rgw_port not in rgw_port_dst_port_pair_list:
                rgw_port_dst_port_pair_list[rgw_port] = { dest_port }
            else:
                rgw_port_dst_port_pair_list[rgw_port].add(dest_port)

        if PORT_TYPE == 'A429':
            A429_TO_A664_DATAFLOW_INSERT_MAP.update(rgw_port_dst_port_pair_list)
        elif PORT_TYPE == 'A825':
            A825_TO_A664_DATAFLOW_INSERT_MAP.update(rgw_port_dst_port_pair_list)
        elif PORT_TYPE == 'Analog':
            Analog_TO_A664_DATAFLOW_INSERT_MAP.update(rgw_port_dst_port_pair_list)
        elif PORT_TYPE == 'RS422':
            RS422_TO_A664_DATAFLOW_INSERT_MAP.update(rgw_port_dst_port_pair_list)
        
        utilxml.write_xml_to_file(root, os.path.join(OUTDIR, self.FILE_NAME))


    def generate_RGW_A664_IN(self, _rdiu_name, _ipaddress, _dst_ins_files):
        self.clear_buffer()

        # dependency
        PORT_TYPE = 'A664'
        RDIU_NAME = _rdiu_name
        # self.FILE_NAME = 'RGW{}_A664_In.v{}.xml'.format(re.search('\d+$', RDIU_NAME).group(), A664_IN_VERSION)
        self.FILE_NAME = 'RGW{}_A664_In.xml'.format(re.search('\d+$', RDIU_NAME).group())

        # build root
        root = self.create_RemoteGateway(type_=PORT_TYPE,
                rdiu_name=RDIU_NAME,
                rdiu_ipaddress=_ipaddress)
        
        port_deltas, elem_deltas = self.getdeltas(_dst_ins_files, type_=PORT_TYPE)
        # a653_side_links = self.find_linked_src_ports(a653_to_type_ports, RDIU_NAME) ### (问题2018-02-22-1) 假设均相连

        linked_ports = self.find_linked_dst_ports(port_deltas, RDIU_NAME) # return: [src, [(physical_name, dst)]]

        #filter pub_ref_pairs by physical ports
        def filter_elem_deltas(linked_ports, elem_deltas):
            rdiu_linked_ports = set([dst for src, dst_list in linked_ports for dst in dst_list])
            new_elem_deltas = dict()
            for src, pub_ref_list in elem_deltas.items():
                new_pub_ref_list = []
                for pr in pub_ref_list:
                    port = RULE.rule7_1_port_parent(pr)
                    if port is not None and port in rdiu_linked_ports:
                        new_pub_ref_list.append(pr)
                if len(new_pub_ref_list) != 0:
                    new_elem_deltas[src] = new_pub_ref_list
            return new_elem_deltas

        elem_deltas = filter_elem_deltas(linked_ports, elem_deltas)
        
        # ----- Part 1 HFSamplingPort constructing
        a653port_elems = self.create_hfsamplingport(linked_ports)

        # --- Self.Port Gateway_Ref Prerequirites 1 ---
        self.gateway_ref_dict = dict()
        for i, src_elem in enumerate(a653port_elems):
            self.gateway_ref_dict[first(linked_ports[i])] = src_elem
        for e in sorted(a653port_elems, key=lambda x: RULE.getproperty(x, 'Name', 'Undefined')):
            root.append(e)
        # ------ Part 1 ends ----------


        # ------ Part 2 begins ------
        # There are two type of structures 
        # 1. <RS42Port/RS422Message[1]/RS422Word[1]>
        # 2. <A429Port/A429Channel[1]/A429Word[1]>

        self._elem_deltas = elem_deltas
        words = set()
        words = set([RULE.rule9_word_parent(src) for src, _ in elem_deltas.items()])
        words.discard(None)


        def getphysical(dst_pub_ref, RDIU_NAME, default='Undefined'):
            port = RULE.rule7_1_port_parent(dst_pub_ref)
            if port is None:
                return default
            physical = RULE.rule1_2_physical_name(port)
            if physical is None:
                return default
            logic_group = GLOB.var.PORT_LOOKUP.get(physical, None)
            if logic_group is None:
                print(Error.nolb, physical)
                return default
            for phy in logic_group:
                if phy.find(RDIU_NAME) == 0:
                    return phy
            return default


        
        def create_A429Word(word, ds):
            a429word = A429Word_A664_In()
            a429word.Name = RULE.getproperty(word, 'Name', 'Undefined')
            a429word.BitOffsetWithinDS = RULE.getproperty(AUNT.getclassdef(word), 'BitOffsetWithinDS', 'Undefined')
            a429word.A429WordSize = RULE.getproperty(AUNT.getclassdef(ds), 'DataSetSize', 'Undefined')
            return etree.Element('A429Word', a429word.toOrderedDict())

        def create_a429channel(a664message):
            a429channel = A429Channel_A664_IN()
            # a429channel.Name = 'Undefined_' + hfxxport.get('Name')+'_Channel' # assign later
            if RULE.getproperty(AUNT.getclassdef(a664message), 'MsgDataProtocolType', 'Undefined') == 'Parametric data':
                a429channel.A429ProtocolType = 'Standard Compliant'
            elif RULE.getproperty(AUNT.getclassdef(a664message), 'MsgDataProtocolType', 'Undefined') == 'A429 Block':
                # a429channel.A429ProtocolType = 'Undefined'
                a429channel.A429ProtocolType = 'Block-Oriented'
            a429channel.TransmissionIntervalMinimum = RULE.getproperty(AUNT.getclassdef(a664message), 'TransmissionIntervalMinimum', 'Undefined')
            return etree.Element('A429Channel', a429channel.toOrderedDict())

        def create_a429port(hfxxport):
            a429port = A429Port_A664_IN()
            # a429port.Name = 'Undefined_' + hfxxport.get('Name') # assign later
            a429port.Direction = 'Source'
            # a429port.Physical = # Assign later
            a429port.RefreshPeriod = RULE.getproperty(AUNT.getclassdef(hfxxport), 'RefreshPeriod', 'Undefined')
            return etree.Element('A429Port', a429port.toOrderedDict())

        def get_gw_pub_refs(elem, elem_deltas):
            """
            Returns
            -------
            physicals : physical names
            port_names : port names
            """
            port_names = []
            physicals = []
            gw_pub_ref_elems = []
            if elem in elem_deltas:

                for dst_pub_ref in elem_deltas[elem]:
                    gw_pub_ref = Gw_Pub_Ref()
                    gw_pub_ref.DestName = RULE.rule1_app_name(dst_pub_ref.getroottree()) + '.' + RULE.getproperty(dst_pub_ref.getparent(), 'Name', 'Undefined')
                    gw_pub_ref.DestGuid = RULE.getproperty(dst_pub_ref.getparent(), 'Guid', 'Undefined')
                    gw_pub_ref = etree.Element('Gw_Pub_Ref', gw_pub_ref.toOrderedDict())
                    port_names.append(RULE.getproperty(RULE.rule7_1_port_parent(dst_pub_ref), 'Name', 'Undefined'))
                    physicals.append(getphysical(dst_pub_ref, RDIU_NAME))
                    gw_pub_ref_elems.append(gw_pub_ref)
            return list(zip(gw_pub_ref_elems, port_names, physicals))

        def create_rs422word(word):
            rs422word = RS422Word_A664_IN()
            rs422word.Name = RULE.getproperty(word, 'Name', 'Undefined')
            rs422word.BitOffsetWithinDS = RULE.getproperty(AUNT.getclassdef(word), 'BitOffsetWithinDS', 'Undefined')
            rs422word.RS422WordSize = RULE.getproperty(AUNT.getclassdef(word), 'RS422WordSize', 'Undefined')
            rs422word.RS422WordID = RULE.getproperty(AUNT.getclassdef(word), 'RS422WordID', 'Undefined')
            return etree.Element('RS422Word', rs422word.toOrderedDict())

        def create_rs422message(a664message):
            rs422message = RS422Message_A664_IN()
            # rs422message.Name = 'Undefined_' + hfxxport.get('Name')+'_Channel' # assign later
            if RULE.getproperty(AUNT.getclassdef(a664message), 'MsgDataProtocolType', 'Undefined') == 'Parametric data':
                rs422message.RS422ProtocolType = 'Standard Compliant'

            rs422message.TransmissionIntervalMinimum = RULE.getproperty(AUNT.getclassdef(a664message), 'TransmissionIntervalMinimum', 'Undefined')
            rs422message.MessageSize = RULE.getproperty(AUNT.getclassdef(a664message), 'MessageSize', 'Undefined')
            return etree.Element('RS422Message', rs422message.toOrderedDict())
            
        def create_rs422port(hfxxport):
            rs422port = RS422Port_A664_IN()
            # rs422port.Name = 'Undefined_' + hfxxport.get('Name')# Assign later
            rs422port.Direction = 'Source'
            # rs422port.Physical = 'Assign later'
            rs422port.RefreshPeriod = RULE.getproperty(AUNT.getclassdef(hfxxport), 'RefreshPeriod', 'Undefined')
            return etree.Element('RS422Port', rs422port.toOrderedDict())

        def set_names_and_add_gw_pub_refs(elem_deltas, origin_word, rgw_word, channel_message, port):
            # compose
            port_names = []
            physicals = []
            at_least_one = False
            # construct DPs
            for dp in origin_word:
                dp_def = AUNT.getclassdef(dp)
                if dp_def is None:
                    continue
                rgw_dp = copy.deepcopy(dp_def)
                self.remove_guid_recursive(rgw_dp)
                self.set_guid_recursive(rgw_dp)
                if not isinstance(rgw_dp, etree._Element) : #TODO: fix later
                    continue
                rgw_word.append(rgw_dp)
                # generate dp level <Gw_Pub_Ref>
                gw_tuple = get_gw_pub_refs(dp, elem_deltas)
                if len(gw_tuple) > 0:
                    at_least_one = True 
                for tup in gw_tuple:
                    physicals.append(third(tup))
                    port_names.append(second(tup))
                    rgw_dp.append(first(tup))

            # getnerate word level <Gw_Pub_Ref>
            gw_tuple = get_gw_pub_refs(origin_word, elem_deltas)
            if len(gw_tuple) > 0:
                at_least_one = True
            for tup in gw_tuple:
                physicals.append(third(tup))
                port_names.append(second(tup))
                rgw_word.append(first(tup))

            if len(port_names) > 0: #(Issue: 2018-03-06-1)
                port_name = 'po' + first(port_names)[2:] + '_Port'
                message_name = 'po' + first(port_names)[2:] + '_Channel'
                physical = first(physicals)

                channel_message.set('Name', message_name)
                port.set('Name', port_name)
                port.set('Physical', physical)
                
            return at_least_one

        def create_copy_ref(origin_word, ds, a664message):
            # copy_ref
            copy_ref = Copy_Ref()
            copy_ref.SrcName = RULE.rule1_app_name(origin_word.getroottree()) + '.' + \
                                RULE.getproperty(a664message, 'Name', 'Undefined') + '.' +  \
                                RULE.getproperty(ds, 'Name', 'Undefined') + '.' + \
                                RULE.getproperty(origin_word, 'Name', 'Undefined')
            copy_ref.SrcGuid = RULE.getproperty(origin_word, 'Guid', 'Undefined')
            return etree.Element('Copy_Ref', copy_ref.toOrderedDict())



        for word in words:

            if word.tag not in ['A429Word', 'RS422Word']:
                print(Error.unknowntype+word.tag, word)
                continue # not possible cause we filtered ealier but checked anyway
            # word
            ## ------ Construct A429Word --------
            temp = RULE.rule9_parentds_a664message_hfxxport(word)
            if temp is None:
                continue
            ds, a664message, hfxxport = temp
            
            if word.tag == 'A429Word':
                a429word = create_A429Word(word, ds)
                a429channel = create_a429channel(a664message)
                a429port = create_a429port(hfxxport)
                a429port.append(a429channel)

                badd = set_names_and_add_gw_pub_refs(elem_deltas, word, a429word, a429channel, a429port)
                if badd:
                    a429channel.append(a429word)
                else:
                    continue

                # copy_ref
                copy_ref = create_copy_ref(word, ds, a664message)
                a429word.append(copy_ref)
    
                # --- Self.Port Gateway_Ref ---
                gateway_refs = self.create_self_gateway_ref([ hfxxport ])
                for gwrf in gateway_refs:
                    a429port.append(gwrf)

                root.append(a429port)

                # ICD back fill
                a429port.base = self.FILE_NAME[0:self.FILE_NAME.find('.')]
                if a429port in A664_TO_A429_DATAFLOW_INSERT_MAP:
                    raise Exception("WOW")
                else:
                    DestGuids = [gw.attrib["DestGuid"] for gw in a429port.findall(".//Gw_Pub_Ref")]
                    elems = [AUNT.getelem(guid) for guid in DestGuids]
                    ports = list(set([RULE.rule7_1_port_parent(e) for e in elems]))
                    A664_TO_A429_DATAFLOW_INSERT_MAP[a429port] = ports

            # ==============  begin with RS422Word ============== #
            elif word.tag == 'RS422Word':
                rs422word = create_rs422word(word)
                rs422message = create_rs422message(a664message)
                rs422port = create_rs422port(hfxxport)
                rs422port.append(rs422message)

                badd = set_names_and_add_gw_pub_refs(elem_deltas, word, rs422word, rs422message, rs422port)
                if badd:
                    rs422message.append(rs422word)
                else:
                    continue

                # copy_ref
                copy_ref = create_copy_ref(word, ds, a664message)
                rs422word.append(copy_ref)

                # --- Self.Port Gateway_Ref ---
                gateway_refs = self.create_self_gateway_ref([ hfxxport ])
                for gwrf in gateway_refs:
                    rs422port.append(gwrf)

                root.append(rs422port)

                # ICD back fill
                rs422port.base = self.FILE_NAME[0:self.FILE_NAME.find('.')]
                if rs422port in A664_TO_RS422_DATAFLOW_INSERT_MAP:
                    raise Exception("WOW")
                else:
                    DestGuids = [gw.attrib["DestGuid"] for gw in rs422port.findall(".//Gw_Pub_Ref")]
                    elems = [AUNT.getelem(guid) for guid in DestGuids]
                    ports = list(set([RULE.rule7_1_port_parent(e) for e in elems]))
                    A664_TO_RS422_DATAFLOW_INSERT_MAP[rs422port] = ports
        #!for

        
        utilxml.write_xml_to_file(root, self.FILE_NAME)




UD = 'Undefined'
class OrderedDictWrapper:
    """
    Wrap normal class to OrderedDict
    """
    def __init__(self):
        pass

    def setattribs(self):
        if not hasattr(self, 'attrib'):
            raise Exception('Child class must has attribute "attrib" string list')
        for a in getattr(self, 'attrib'):
            setattr(self, a, UD)

    def toOrderedDict(self):
        if not hasattr(self, 'attrib'):
            raise Exception('Child class must has attribute "attrib" string list')
        key = getattr(self, 'attrib')
        value = [getattr(self, k) for k in key]
        return OrderedDict(zip(key, value))
        

# ---- Element Class Definition

class RemoteGateway(OrderedDictWrapper):
    def __init__(self):
        # self.attrib = ['Name', 'Guid', 'XsdVersion', 'Hardware', 'IpAddress']
        self.attrib = ['Name', 'Guid', 'XsdVersion', 'Hardware']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class TypePort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'Direction', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class CANPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'CANMessageProtocolType', 'Direction', 'MessageID', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class AnalogPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'RIUTemplate', 'Direction', 'UDC', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A653TypePort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'Direction', 'MessageSize', 'Networks', 'PathName', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class Dataflow_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid']
        super().setattribs()

class HFSPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction', 'MessageSize', 'Networks', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class HFQPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction', 'MessageSize', 'Networks', 'QueueLength', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A664Message(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'EdeEnable', 'MessageOverhead', 'MessagePad', 'MessageSize', 'MsgDataProtocolType', 'SubVLID', 'TransmissionIntervalMinimum', 'VLID', 'RequiredSubVLID']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'
    
class DS(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ByteOffsetFSF', 'ByteOffsetWithinMsg', 'DataSetSize', 'DsDataProtocolType']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Channel_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'A429ProtocolType', 'TransmissionIntervalMinimum']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Port_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction', 'Physical', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Word(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Word_A664_In(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS', 'A429WordSize']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Word(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'RS422WordID', 'RS422WordSize', 'BitOffsetWithinDS']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Word_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS', 'RS422WordSize', 'RS422WordID']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Message_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'RS422ProtocolType', 'TransmissionIntervalMinimum', 'MessageSize']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Port_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction', 'Physical', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class DP(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS', 'DataFormatType', 'ParameterSize', 'TransmissionIntervalMinimum']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class Copy_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid']
        super().setattribs()

class Gw_Pub_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['DestName', 'DestGuid']
        super().setattribs()

class Gateway_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid']
        super().setattribs()

class FSS(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ByteOffsetFSF', 'ByteOffsetWithinMsg', 'DataSetSize', 'DsDataProtocolType']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class FSB(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS', 'DataFormatType', 'ParameterSize']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class Object:
    def __init__(self): pass


def get_all_switchs(file_man):
    """
    Switches

    Parameters
    ----------
    file_man : FileManager
        The file manager for quick accessing XML
    
    Returns
    -------
    acs : list of unique ACS names
    """
    return ['ACS1', 'ACS2']


def get_all_switchs____(file_man):
    """
    Switch names has two different format: XX or XX.XX
    Iterate through all files to get <ACS> <ARS>
    """
    files = file_man.get_all_files()
    switches = iter(RULE.rule2_switch_names(file_man.getxmltree(x)) for x in files)
    switches = list(itertools.chain.from_iterable(switches))
    return switches

def get_all_hws(file_man, switch_hw):
    return RULE.rule3_catogory_hardwares(file_man, switch_hw)

def get_all_apps(file_man, internal_hw, peripheral_hw, switches):
    return RULE.rule4_category_apps(file_man, internal_hw, peripheral_hw, switches)

def get_rdius(internal_hw):
    return RULE.rule5_rdius(internal_hw)

def get_logicalbus_lookup_table(file_man):
    return RULE.rule8_logicalbus_lookup_table(file_man)


def refill_ICD_(INSERT_MAP):
    
    for rgw_elem, icd_elems in INSERT_MAP.items():
        for icd_e in icd_elems:
            if icd_e.find("Dataflow_Ref") != None:
                icd_e.remove(icd_e.find("Dataflow_Ref"))
            dataflow = Dataflow_Ref()
            dataflow.SrcName = rgw_elem.base+'.'+ rgw_elem.attrib['Name']
            dataflow.SrcGuid = getproperty(rgw_elem, 'Guid')
            icd_e.append(etree.Element("Dataflow_Ref", dataflow.toOrderedDict()))

    elems_write = itertools.chain.from_iterable([x for _, x in INSERT_MAP.items()])
    roots_write = set([x.getroottree().getroot() for x in elems_write])
    for root in roots_write:
        file_path = unquote(root.base)
        if "file:/" in file_path: #windows specfic
            file_path = file_path[len("file:/"):]
        if False == os.path.exists(file_path+'.bak'):
            os.rename(file_path, file_path+'.bak')
        utilxml.write_xml_to_file(root, file_path)

    INSERT_MAP.clear()

def refill_ICD_A664_IN():
    """
    fill back dataflow to peripheral equitment files
    """
    merged_map = {**A664_TO_A429_DATAFLOW_INSERT_MAP, **A664_TO_RS422_DATAFLOW_INSERT_MAP}
    for rgw_elem, icd_elems in merged_map.items():
        for icd_e in icd_elems:
            if icd_e.find("Dataflow_Ref") != None:
                icd_e.remove(icd_e.find("Dataflow_Ref"))
            dataflow = Dataflow_Ref()
            dataflow.SrcName = rgw_elem.base+'.'+ rgw_elem.attrib['Name']
            dataflow.SrcGuid = getproperty(rgw_elem, 'Guid')
            icd_e.append(etree.Element("Dataflow_Ref", dataflow.toOrderedDict()))

    elems_write = itertools.chain.from_iterable([x for _, x in merged_map.items()])
    roots_write = set([x.getroottree().getroot() for x in elems_write])
    for root in roots_write:
        file_path = unquote(root.base)
        if "file:/" in file_path: #windows specfic
            file_path = file_path[len("file:/"):]
        if False == os.path.exists(file_path+'.bak'):
            os.rename(file_path, file_path+'.bak')
        utilxml.write_xml_to_file(root, file_path)

    A664_TO_A429_DATAFLOW_INSERT_MAP.clear()
    A664_TO_RS422_DATAFLOW_INSERT_MAP.clear()
        
def refill_ICD(route_builder, dst_list, *, type_):
    optional_pair = route_builder.getdeltas_V2(dst_list, type_=type_)
    if None == optional_pair: 
        print("[Info]: None of " + type_ + " found. No dataflows is refilled.")
        return
    port_deltas, _ = optional_pair
    for src, dst_list in port_deltas.items():
        for dst in dst_list:
            if dst.find("Dataflow_Ref") != None:
                dst.remove(dst.find("Dataflow_Ref"))
            dataflow = Dataflow_Ref()
            dataflow.SrcName = RULE.rule1_app_name(src.getroottree())+'.'+ src.attrib['Name']
            dataflow.SrcGuid = getproperty(src, 'Guid')
            dst.append(etree.Element("Dataflow_Ref", dataflow.toOrderedDict()))

    elems_write = itertools.chain.from_iterable([dst_list for _, dst_list in port_deltas.items()])
    roots_write = set([x.getroottree().getroot() for x in elems_write])
    for root in roots_write:
        file_path = unquote(root.base)
        if "file:/" in file_path: #windows specfic
            file_path = file_path[len("file:/"):]
        if False == os.path.exists(file_path+'.bak'):
            os.rename(file_path, file_path+'.bak')
        utilxml.write_xml_to_file(root, file_path)


if INPUT_TYPE[:1] == "BP":
    get_all_switchs = get_all_switchs
else:
    get_all_switchs = get_all_switchs____
        


GLOB = Object()
GLOB.var = Object() # temp variables

GLOB.default_file_manager = utilxml.FileManager(CWD)
AUNT = GLOB.default_aunt = utilxml.Aunt(GLOB.default_file_manager)

GLOB.var.switch_hw = get_all_switchs(GLOB.default_file_manager)
GLOB.var.internal_hw, GLOB.var.peripheral_hw   = get_all_hws(GLOB.default_file_manager, GLOB.var.switch_hw)
if DEBUG:
    print("[Info] Internal hardwares ----- \n", GLOB.var.internal_hw)
    print("[Info] Peripheral hardwares ----- \n",  GLOB.var.peripheral_hw)
GLOB.var.internal_app, GLOB.var.peripheral_app = get_all_apps(GLOB.default_file_manager,
                                                              GLOB.var.internal_hw, GLOB.var.peripheral_hw, GLOB.var.switch_hw)
if DEBUG:
    print("[Info] Internal apps ----- \n", GLOB.var.internal_app)
    print("[Info] Peripheral apps ----- \n", GLOB.var.peripheral_app)

GLOB.var.RDIU_NAMES = get_rdius(GLOB.var.internal_hw)
if len(GLOB.var.RDIU_NAMES) == 0:
    raise Exception(Error.nordiu)

# TODO: implement ip addresses later
GLOB.var.RDIU_ADDRS = [''] * len(GLOB.var.RDIU_NAMES)


GLOB.var.PORT_LOOKUP = get_logicalbus_lookup_table(GLOB.default_file_manager)

import time
if __name__ == "__main__":

    VAR = GLOB.var

    parser = argparse.ArgumentParser("RGW file Generator v{}".format(SOFTWARE_VERSION))
    args = parser.parse_args()
    clock = time.clock()

    route_builder = RouteBuilder()

    for rdiu, ip in zip(VAR.RDIU_NAMES, VAR.RDIU_ADDRS):
        
        # route_builder.generate_RGW_IN(rdiu, ip, VAR.internal_app, type_='A429')
        # refill_ICD_(A429_TO_A664_DATAFLOW_INSERT_MAP)

        # route_builder.generate_RGW_IN(rdiu, ip, VAR.internal_app, type_='A825')
        # refill_ICD_(A825_TO_A664_DATAFLOW_INSERT_MAP)

        # route_builder.generate_RGW_IN(rdiu, ip, VAR.internal_app, type_='Analog')
        # refill_ICD_(Analog_TO_A664_DATAFLOW_INSERT_MAP)
        
        # route_builder.generate_RGW_IN(rdiu, ip, VAR.internal_app, type_='RS422')
        # refill_ICD_(RS422_TO_A664_DATAFLOW_INSERT_MAP)
        route_builder.generate_RGW_A664_IN(rdiu, ip, VAR.peripheral_app)
        # refill_ICD_A664_IN()

    # refill_ICD(route_builder, VAR.peripheral_app, type_='A429_TO_A429')
    # refill_ICD(route_builder, VAR.peripheral_app, type_='RS422_TO_RS422')
    # refill_ICD(route_builder, VAR.internal_app, type_='A664_TO_A664')

    print("Time Elapse: {}".format(time.clock() - clock))
