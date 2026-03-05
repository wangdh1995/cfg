import argparse
import os
import RGW_
from RGW_.gatewayconfig import GatewayConfig
import ICDINFO_
from ICDINFO_.icdexpert import IcdExpert
from ICDINFO_.rdiuconfig import RDIUConfig

CFG_VERSION: str = ICDINFO_.VERSION
RGW_VERSION: str = RGW_.VERSION

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="rgw generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")

    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD")
    parser.add_argument("-o", "--OUT_DIR", required=True,
                        help="output folder location")
    parser.add_argument("-r", "--RGW_DIR", required=True,
                        help="folder location of rgw")
    parser.add_argument("-v", "--VL_PATH", required=True,
                        help="folder location of ICD")
    args = parser.parse_args()

    if not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.OUT_DIR)):
        print("output file path is not valid! \nuse -h for help")
        exit(-1)
    if not os.path.isfile(args.VL_PATH):
        print("vlpath is not valid! \nuse -h for help")
        exit(-1)
    if not os.path.isdir(args.RGW_DIR):
        print("output file path is not valid! \nuse -h for help")
        exit(-1)
    
    icdverison = os.path.split(args.ICD_DIR)[-1]
    icdexpert = IcdExpert(icdpath=args.ICD_DIR)
    rdiuconfig = RDIUConfig(outdir=args.OUT_DIR, version=icdverison)
    rdiuconfig.rbind("hw_type_class_fpath_list", icdexpert)
    rdiuconfig.eval(timeit=True)

    digitalio_cfg_path = os.path.join(args.OUT_DIR, "DigitalIOConfig.xml")
    analogio_cfg_path = os.path.join(args.OUT_DIR, "AnalogIOConfig.xml")
    gateway_cfg_path = os.path.join(args.OUT_DIR, "GatewayConfig.xml")
    gatewayconfig = GatewayConfig(
        version=icdverison, outpath=gateway_cfg_path, icddir=args.ICD_DIR, rgwdir=args.RGW_DIR,vlpath=args.VL_PATH,\
        digitalto_path=digitalio_cfg_path,analogio_path=analogio_cfg_path)
    gatewayconfig.update()

