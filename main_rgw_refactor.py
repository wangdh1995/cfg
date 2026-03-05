import os
import argparse
from xo.crawler import XmlMapper
from RGW_Reflactor.rgwinbuild import RgwInBuild
from x3 import xml2tree

def xmlmapper_all(remote_path:str):
    remote_root = xml2tree(remote_path).getroot()
    icd_version = remote_root.get("icd_version")
    if "BP2.0" == icd_version:
        from RGW_Reflactor.RemoteInfo_model_bp2_0 import RemoteInfo
        all_ = XmlMapper(args.REMOTE_PATH, RemoteInfo).parse()
    elif "MSE" == icd_version:
        from RGW_Reflactor.RemoteInfo_model_mse import RemoteInfo
        all_ = XmlMapper(args.REMOTE_PATH, RemoteInfo).parse()
    else:
        all_ = None
    return all_

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="rgw generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")

    parser.add_argument("-i", "--REMOTE_PATH", required=True,
                        help="location of RemoteInfo.xml")
    parser.add_argument("-o", "--OUT_DIR", required=True,
                        help="output folder location")
    args = parser.parse_args()

    if not os.path.isfile(args.REMOTE_PATH):
        print("RemoteInfo.xml is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.OUT_DIR)):
        os.makedirs(os.path.dirname(args.OUT_DIR))
        print("create dir " + args.OUT_DIR)

    all_ = xmlmapper_all(args.REMOTE_PATH)
    if all_ is None:
        print("Unsupported ICD version!")
        exit(-1)

    rgwbuid = RgwInBuild(all_,args.OUT_DIR)
    rgwbuid.build_rgw()
    print("done")