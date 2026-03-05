import sys
import os
import time
import pickle
import asyncio
import threading
import argparse, glob
from multiprocessing import Pool
from functools import partial
from urllib.parse import unquote
from collections import defaultdict

import progressbar
import xo
xo.set_log_level(level="INFO")

class rotatingBar(threading.Thread):
    
    def __init__(self, prefix:str="Processing..."): 
        
        super().__init__()
        self._stopper = threading.Event() 

        self.pbar = progressbar.ProgressBar(widgets=[ progressbar.Bar(marker=progressbar.RotatingMarker()) ], 
                                        prefix=prefix, 
                                        max_value=sys.maxsize, 
                                        redirect_stdout=True)

    # function using _stop function 
    def stop(self):
        self._stopper.set() 
  
    def stopped(self): 
        return self._stopper.isSet() 
  
    def run(self): 
        
        self.pbar.start()     

        while True:
            if self.stopped(): 
                break
            self.pbar += 10
        
        self.pbar.finish()

from loguru import logger
logger.disable("xo")

from xo.crawler import XmlMapper, XmlLinker
from xo.crawler.common import xml2tree

from RGW_Reflactor.remotebuilder import RemoteBuilder
import RGW_Reflactor.c919_finder # every important
import RGW_Reflactor.bp2_0_finder
 
def import_model(icd_version:str):
    if icd_version == "MSE":
        from RGW_Reflactor.c919_model import LRUClass, LRU, HostedFunctionClass, HostedFunction, LogicalBuses, \
        RIUClass, RIU, RIUApplicationClass, RIUApplication, ACSClass, ARSClass, ARS, \
        SwitchApplicationClass, SwitchApplication, A653ApplicationComponentClass, \
        A653ApplicationComponent, CCR, GPMClass  

        classes =  { cls.__name__: cls for cls in [LRUClass, LRU, HostedFunctionClass, HostedFunction, LogicalBuses, 
                        RIUClass, RIU, RIUApplicationClass, RIUApplication, ACSClass, ARSClass, ARS, 
                        SwitchApplicationClass, SwitchApplication, A653ApplicationComponentClass, 
                        A653ApplicationComponent, CCR, GPMClass] }
    #!if
    elif icd_version == "BP2.0": 
        from RGW_Reflactor.bp2_0_model import LRUClass, LRU, HostedFunctionClass, HostedFunction, LogicalBuses, \
        RIUClass, RIU,  A653ApplicationComponentClass, \
        A653ApplicationComponent,GPNSUClass,GPNSU

        classes =  { cls.__name__: cls for cls in [LRUClass, LRU, HostedFunctionClass, HostedFunction, LogicalBuses, 
                        RIUClass, RIU,A653ApplicationComponentClass, 
                        A653ApplicationComponent,GPNSUClass,GPNSU] }
    #!elif
    else:
        return None
    #!else
    
    return classes

def parse_xml(fpath_class_tuple):
    fpath, classes = fpath_class_tuple
    tree = xml2tree(fpath)
    root = tree.getroot()

    if root.tag in classes:
        return ( root.tag, XmlMapper(fpath, classes[root.tag]).parse() )
    else:
        logger.warning(f"File { unquote(root.base) } is not parsing since no model defined.")


def initialize_env_variables(zipped_list):

    def set_guid_map_except_logic_bus():
        """ initialize all elements with Guid into dictionary
        @Notice:
          Nezha (2019-09-05 13:55:39):
        
          LogicalBuses/LB/Por_Ref@Guid is same as it's PhysPort@Guid
        
          So we exclude guid here, if you want to deal with LogicalBuses,
              please deal with it by your own code.
          ...
        """
        guid_map = defaultdict( lambda: [ ] )
        for tag, model_tree in zipped_list:
            for xpath, item in model_tree.items():
                if "LB.Port_Ref" in item.getClassQualName():
                    continue

                attr = item.getAttr("Guid")
                if attr is None:
                    pass # not having Guid attribute
                else:
                    guid_map[attr].append( item )
        
        # replace one-item array into plain
        for guid, arr in guid_map.items():
            if len(arr) == 1:
                guid_map[ guid ] = arr[ 0 ]
            else:
                logger.error(f"Multiple objects with same Guid: {guid} are found in ICD.")
        #endfor
        return guid_map
    
    return {
        "guid_map_except_logicbus": set_guid_map_except_logic_bus()
    }

        
if __name__ == "__main__":

    since = time.time()

    parser = argparse.ArgumentParser(
        description="ICD Parser 2019-09-02 09:54:30")

    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD")
    parser.add_argument("-o", "--OUT_PATH", required=True,
                        help="output path location")
    parser.add_argument("-v", "--ICD_VERSION", required=True,
                        help="icd verison")
    args = parser.parse_args()

    if not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.OUT_PATH)):
        os.makedirs(os.path.dirname(args.OUT_PATH))
        print("create dir " + args.OUT_PATH)

    classes = import_model(args.ICD_VERSION)
    if classes is None:
        print("Unsupported ICD version!")
        exit(-1)

    pickle_name = "icd_" + args.ICD_VERSION + ".pickle"
    if os.path.isfile(pickle_name):
        logger.info(f'Load ICD model from pickle ...')
        with open(pickle_name, 'rb') as file:
            all_ = pickle.load(file)
    else:
        xml_list = glob.glob("{}/**/*.xml".format(args.ICD_DIR), recursive=True)
        xml_class_tuple_list = [(xml, classes) for xml in xml_list]
        logger.info(f'Read ICD from location "{args.ICD_DIR}"')
        #TODO: uncomment it later
        with Pool(processes=2) as pool:
            pbar = progressbar.ProgressBar(prefix="Parsing xml files...", max_value=len(xml_class_tuple_list), redirect_stdout=True)
            all_ = list( pbar( pool.imap(parse_xml, xml_class_tuple_list) ) )
        # pickle it
        # all_ = [parse_xml(xml) for xml in xml_list]

        with open(pickle_name, 'wb') as file:
            pickle.dump(all_, file)

    orm_list = [ item[1] for item in all_ if item is not None ]
    tag_list = [ item[0] for item in all_ if item is not None ]
    
    logger.info(f'Linking...')
    linker = XmlLinker( orm_list, classes.values() )
    
    # initialize environment variables
    env_variables = initialize_env_variables( zip( tag_list, orm_list ) )

    linker.set_env( env_variables )
    linker.link()
    
    time_elapsed = time.time() - since
    logger.info( f'WallTime: {int(time_elapsed)}s.' )

    tag_items_tuple_list = list(filter(lambda x: x, all_))
    guid_item_except_logicbus_map = env_variables['guid_map_except_logicbus']
    remotebuilder = RemoteBuilder(args.ICD_VERSION,tag_items_tuple_list,guid_item_except_logicbus_map)
    remotebuilder.build_remoteinfo(args.OUT_PATH)



    
