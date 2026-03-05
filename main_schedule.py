import argparse
import os
from ConverICD import schedule

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="schedule generate - build on 2019-02-26 10:49:31 - last version 93184a6d62")

    parser.add_argument("-i", "--ICD_DIR", help="folder location of ICD")
    parser.add_argument("-a", "--APPINFO_PATH", required=True,  help="file path of appinfo.xml")
    parser.add_argument("-s", "--SCHEDULE_OUT_PATH", required=True, help="folder location of ICD")
    args = parser.parse_args()

    if args.ICD_DIR is None or not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")

    if not os.path.isdir(os.path.dirname(args.SCHEDULE_OUT_PATH)):
        print("output file path is not valid! \nuse -h for help")

    schedule.output_schedule(args.ICD_DIR, args.APPINFO_PATH, args.SCHEDULE_OUT_PATH)
