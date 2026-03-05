import argparse
import os

import common
from x3 import x3, x3_group, xml2file,xml2tree
from ConverICD.rdiutopo import buid_rdiutopo

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description=" generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")

    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD")
    parser.add_argument("-o", "--APPINFO_OUT_PATH", required=True,
                        help="output folder location")
    parser.add_argument("-t", "--TOPO_OUT_PATH", required=True,
                        help="output file path")
    # parser.add_argument("-r", "--RDIU_OUT_PATH", required=True,
    #                     help="output file path")
    args = parser.parse_args()

    if not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.APPINFO_OUT_PATH)):
        try:
            os.mkdir(os.path.dirname(args.APPINFO_OUT_PATH))
        except FileNotFoundError:
            print("APPINFO_OUT_PATH is not valid! \nuse -h for help")
            exit(-1)
    
    if not os.path.isdir(os.path.dirname(args.TOPO_OUT_PATH)):
        print("TOPO_OUT_PATH is not valid! \nuse -h for help")
        exit(-1)
    
    icdreader = common.IcdReader(args.ICD_DIR)
    print("writing xml {}...".format(args.TOPO_OUT_PATH))
    xml2file(icdreader._topo_root,args.TOPO_OUT_PATH)
 
    print("writing xml {}...".format(args.APPINFO_OUT_PATH))
    xml2file(icdreader._appinfo_root,args.APPINFO_OUT_PATH)

    # print("writing xml {}...".format(args.RDIU_OUT_PATH))
    # xml2file(buid_rdiutopo(args.ICD_DIR),args.RDIU_OUT_PATH)
    