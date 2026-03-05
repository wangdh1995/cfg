from x3 import x3, xml2file,xml2tree
from typing import Dict, Set, Any
import argparse
import os

# icdPath = "D:\\ConfigTool_LTE\\TT-FC\\ICD_Workbench.xml"
# expPath = "D:\\ConfigTool_LTE\\TT-FC\\ICD_Workbench_Reverse.xml"

def icdCompoare(icdPath:str, expPath:str):

    icd_root = x3(xml2tree(icdPath).getroot())
    exp_root = x3(xml2tree(expPath).getroot())

    id_block_dict:Dict[str, x3] = dict()
    for block in exp_root.selectall("block"):
        id_block_dict[block.attrib("ID")] = block

    consistant_tag = 1
    blockID_set:Set[str] = set()
    for block in icd_root.selectall("block"):
        blockID = block.attrib("ID")
        blockID_set.add(blockID)
        if blockID not in id_block_dict:
            print("There is no ID=\"{0}\" in export file!".format(blockID))
            consistant_tag = 0
            continue
        if block.attrib("source") != id_block_dict[blockID].attrib("Source"):
            print("source is not consistant with icd in block {0}".format(blockID))
            consistant_tag = 0

        if block.attrib("size") != id_block_dict[blockID].attrib("size"):
            print("size is not consistant with icd in block {0}".format(blockID))
            consistant_tag = 0
        
        icd_distribution_set:Set[str] = set()
        exp_distribution_set:Set[str] = set()
        for distribution in block.selectall("distribution"):
            icd_distribution_set.add(distribution.attrib("Name"))
        for distribution in id_block_dict[blockID].selectall("distribution"):
            exp_distribution_set.add(distribution._elem.text)
                
        if len(icd_distribution_set.difference(exp_distribution_set)) != 0 or len(exp_distribution_set.difference(icd_distribution_set)) != 0:
            print("distribution is not consistant with icd in block {0}".format(blockID))
            consistant_tag = 0

    for blockID in id_block_dict:
        if blockID not in blockID_set:
            print("There is no ID=\"{0}\" in icd file!".format(blockID))
            consistant_tag = 0

    if consistant_tag == 1:
        print("The export file is consistant with icd!")
    
# icdCompoare(icdPath, expPath)

if __name__ == "__main__":
    
    parser = argparse.ArgumentParser(description="icd and export file compare")

    parser.add_argument("-i", "--ICD_PATH", required=True, help="file path of icd")
    parser.add_argument("-e", "--EXP_PATH", required=True, help="file path of export")

    args = parser.parse_args()

    if args.ICD_PATH is None or not os.path.isfile(args.ICD_PATH):
        print("ICD path is not valid! \nuse -h for help")

    if args.EXP_PATH is None or not os.path.isfile(args.EXP_PATH):
        print("export path is not valid! \nuse -h for help")

    icdCompoare(args.ICD_PATH, args.EXP_PATH)

