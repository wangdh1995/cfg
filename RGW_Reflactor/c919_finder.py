

import itertools

from loguru import logger

from .c919_model import LRUClass, LRU, HostedFunctionClass, HostedFunction, LogicalBuses, \
                  RIUClass, RIU, RIUApplicationClass, RIUApplication, ACSClass, ARSClass, ARS, \
                  SwitchApplicationClass, SwitchApplication, A653ApplicationComponentClass, \
                  A653ApplicationComponent, CCR, GPMClass

from xo.crawler.common import get_all_class_types





#------------ Happy Finders ----------#
#
#
def common_GuidDef_finder(env_vars, model):
    
    classDef = env_vars["guid_map_except_logicbus"].get(model.GuidDef, None)
    if classDef is None:
        logger.warning(f"'Class' object of {model.getClassQualName()}, GuidDef:{model.GuidDef} is not found in ICD.")
        return None
    elif type(classDef) == list:
        raise RuntimeError(f"Multiple 'Class' object of {model.getClassQualName()}, GuidDef:{model.GuidDef} is found in ICD.")
    else:
        return classDef


def common_SrcGuid_finder(env_vars, model):

    srcObj = env_vars["guid_map_except_logicbus"].get(model.SrcGuid, None)
    if srcObj is None:
        logger.warning(f"'Reference' object of {model.getClassQualName()}, SrcGuid:{model.SrcGuid} is not found in ICD.")
        return None
    elif type(srcObj) == list:
        raise RuntimeError(f"Multiple 'Reference' object of {model.getClassQualName()}, SrcGuid:{model.SrcGuid} is found in ICD.")
    else:
        return srcObj

def common_rgw_DestGuid_finder(env_vars, model):
    dstObj = env_vars["guid_map_except_logicbus"].get(model.DestGuid, None)
    if dstObj is None:
        logger.warning(f"'Reference' object of {model.getClassQualName()}, DestGuid:{model.DestGuid} is not found in ICD.")
        return None
    elif type(dstObj) == list:
        raise RuntimeError(f"Multiple 'Reference' object of {model.getClassQualName()}, DestGuid:{model.DestGuid} is found in ICD.")
    else:
        return dstObj
#
#
#------------ ! Happy Finders ----------#



def assign_every_finder():
    any_classes = [ get_all_class_types(mcls) for mcls in [ LRUClass, LRU, HostedFunctionClass, HostedFunction, LogicalBuses, 
                                                            RIUClass, RIU, RIUApplicationClass, RIUApplication, ACSClass, ARSClass, ARS, 
                                                            SwitchApplicationClass, SwitchApplication, A653ApplicationComponentClass, 
                                                            A653ApplicationComponent, CCR, GPMClass ] ]

    any_classes = list( itertools.chain.from_iterable( any_classes ) )

    #-----------------------------------------
    #   Find `classDef` Classes by GuidDef .....
    #
    for mcls in any_classes:
        if mcls.getField("classDef") is not None:
            mcls.getField("classDef").finder = common_GuidDef_finder
    #endfor

    #-----------------------------------------
    #   Find `srcObj` source object by SrcGuid .........
    #
    for mcls in any_classes:
        if mcls.getField("srcObj") is not None:
            mcls.getField("srcObj").finder = common_SrcGuid_finder

# when this package is imported, assign every classDef foreign key finder
#
assign_every_finder()