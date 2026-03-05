

from lxml import etree
import argparse
import os
import util
import glob
import random
VALUE_MAX_LEN = 38
CHAR_ARRAY = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z',
           'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'Z', 'X', 'C', 'V', 'B', 'N', 'M',
           '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '_', '.', '(', ')']
def get_ran_str():
    len_ran = random.randint(1, VALUE_MAX_LEN)
    str_temp = ''
    while len_ran != 0:
        index = random.randint(1, len(CHAR_ARRAY))
        str_temp = str_temp + CHAR_ARRAY[index-1]
        len_ran = len_ran - 1
    #!while
    return str_temp

     
def get_node(node, garble):
    for element in node.iter():
        for name, value in element.items():
            rand = random.randint(1, 100)
            if rand > garble:
                continue
            str_temp = get_ran_str()
            element.set(name, str_temp)
            #!if
        #!for
    #!for

        


def get_file(inpath, outpath, garble):
    fn_arr_in = inpath.split('\\')
    for fn in glob.glob(inpath + os.sep + '**', recursive = True): # '*'代表匹配所有文件
        print(fn)
        if os.path.isdir(fn): 
            continue 
        #!if
        else:
            if fn.endswith('xml'):
                root = util.xml2tree(fn).getroot()
                get_node(root, garble)
                fn_arr_file_in = fn.split('\\')
                for i in fn_arr_in:
                    fn_arr_file_in.remove(i)
                #!for
                fn_str_mid = '\\'.join(fn_arr_file_in)
                outpath_temp = os.path.join(outpath,fn_str_mid)
                outpath_path = outpath_temp.replace(os.path.basename(outpath_temp), '')
                if not os.path.isdir(outpath_path):
                    os.makedirs(outpath_path)
                #!if
                if not root is None:       
                    util.xml2file(root, outpath_temp)
                #!if
            #!if
            else:
                continue
            #!else
        #!else
    #!for

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description = "XML garbler")
    parser.add_argument("-i", "--IN_DIR", required = True,
                        help = "input directory")
    parser.add_argument("-o", "--OUT_DIR", required = True,
                        help = "output directory")
    parser.add_argument("-g", "--garble", default = 30, type = int,
                        help = "garble parameters percent")
    args = parser.parse_args()

    if not os.path.isdir(args.IN_DIR):
        print("IN folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(args.OUT_DIR):
        os.mkdir(args.OUT_DIR)

    if not isinstance(args.garble,int):
        print("garble is not valid!")
        exit(-1)

    get_file(args.IN_DIR, args.OUT_DIR, args.garble)



