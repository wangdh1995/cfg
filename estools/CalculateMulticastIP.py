UD = "UNDEFINED"
samplingPorts = ["HFSamplingPort", "A653SamplingPort"]
queuingPorts = ["HFQueuingPort", "A653QueuingPort"]

def calculate_multicast_ipaddress(vlid):
    try:
        vlid = int(vlid)
    except ValueError:
        return "UNDEFINDE"
    third_pos = str((vlid >> 8) & 0xff)
    fourth_pos = str(vlid & 0xff)
    return '224.224.{}.{}'.format(third_pos, fourth_pos)

def strtohex(value):
    return "{0:#0{1}x}".format(int(value), 10)