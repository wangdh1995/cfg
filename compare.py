# 用于验证生成的ES.xml是否和之前版本一致
# 朱奥林改过pyx3， 记得在自己笔记本里面加上

from x3 import x3, xml2tree
import os

origin_es = "ES/"
current_es = "ES2/"
ories = []
cures = []
orimodule = []
curmodule = []

if __name__ == '__main__':
    for fileroot, dirs, files in os.walk(origin_es):
        for file in files:
            filepath = os.path.join(fileroot, file)
            if -1 != filepath.find("ES.xml"):
                ories.append(filepath)
            elif -1 != filepath.find("module.xml"):
                orimodule.append(filepath)
            else:
                pass
    for fileroot, dirs, files in os.walk(current_es):
        for file in files:
            filepath = os.path.join(fileroot, file)
            if -1 != filepath.find("ES.xml"):
                cures.append(filepath)
            elif -1 != filepath.find("module.xml"):
                curmodule.append(filepath)
            else:
                pass
    str1 = " xmlns:xi=\"http://www.w3.org/2001/XInclude\" xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\" xmlns=\"http://www.windriver.com/vxWorks653/ConfigRecord\" xsi:schemaLocation=\"http://www.windriver.com/vxWorks653/ConfigRecord ../xml/cleanschema/Module.xsd\""
    def rep(str):
        str.replace(str1, "")
        str.replace("xi:include", "include")
    for i in orimodule:
        with open(os.path.abspath(i), 'r') as filehandle:
            lines = filehandle.readlines()
            lines = [line.replace(str1, "") for line in lines]
            lines = [line.replace("xi:include", "include") for line in lines]
        with open(os.path.abspath(i), 'w') as filehandle:
            filehandle.writelines(lines)
    for i in curmodule:
        with open(i, 'r+') as filehandle:
            lines = filehandle.readlines()
            lines = [line.replace(str1, "") for line in lines]
            lines = [line.replace("xi:include", "include") for line in lines]
        with open(os.path.abspath(i), 'w') as filehandle:
            filehandle.writelines(lines)

    espairs = [(file1, file2) for file1 in ories for file2 in cures if os.path.basename(os.path.dirname(file1)) == os.path.basename(os.path.dirname(file2))]
    moldulepairs = [(file1, file2) for file1 in orimodule for file2 in curmodule if
               os.path.basename(os.path.dirname(file1)) == os.path.basename(os.path.dirname(file2))]
    for filepair in espairs:
        oriroot = x3(xml2tree(filepair[0]).getroot())
        curroot = x3(xml2tree(filepair[1]).getroot())
        flag1 = len(oriroot.selectall('.//SendPort')) == len(curroot.selectall('.//SendPort'))
        flag2 = len(oriroot.selectall('.//ReceivePort')) == len(curroot.selectall('.//ReceivePort'))
        flag3 = len(oriroot.selectall('.//ES_SndVL')) == len(curroot.selectall('.//ES_SndVL'))
        flag4 = len(oriroot.selectall('.//ES_RcvVL')) == len(curroot.selectall('.//ES_RcvVL'))
        flag5 = len(oriroot.selectall('.//ES_SndVL/DstESNameList')) == len(curroot.selectall('.//ES_SndVL/DstESNameList'))
        flag6 = len(oriroot.selectall('.//ES_SndVL/ICDItem')) == len(curroot.selectall('.//ES_SndVL/ICDItem'))
        flag7 = len(oriroot.selectall('.//ES_RcvVL/DstESNameList')) == len(curroot.selectall('.//ES_RcvVL/DstESNameList'))
        flag8 = len(oriroot.selectall('.//ES_RcvVL/ICDItem')) == len(curroot.selectall('.//ES_RcvVL/ICDItem'))
        print(len(oriroot.selectall('.//SendPort')))
        print(flag1 and flag2 and flag3 and flag4 and flag5 and flag6 and flag7 and flag8)
    print('--------------------------------------')
    for filepair in moldulepairs:
        oriroot = x3(xml2tree(filepair[0]).getroot())
        curroot = x3(xml2tree(filepair[1]).getroot())
        flag1 = len(oriroot.selectall('.//Applications/Application')) == len(curroot.selectall('.//Applications/Application'))
        flag2 = len(oriroot.selectall('.//Ports/QueuingPort')) == len(curroot.selectall('.//Ports/QueuingPort'))
        flag3 = len(oriroot.selectall('.//Ports/SamplingPort')) == len(curroot.selectall('.//Ports/SamplingPort'))
        flag4 = len(oriroot.selectall('.//PartitionDescription/Application')) == len(curroot.selectall('.//PartitionDescription/Application'))
        flag5 = len(oriroot.selectall('.//Channel')) == len(curroot.selectall('.//Channel'))
        flag6 = len(oriroot.selectall('.//Payloads/PartitionPayload')) == len(curroot.selectall('.//Payloads/PartitionPayload'))
        print(len(curroot.selectall('.//Applications/Application')))
        print(flag2)
        print(flag1 and flag2 and flag3 and flag4 and flag5)



