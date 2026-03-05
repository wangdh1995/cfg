
# def roundto(num, base, upper=True):
#     if num % base == 0:
#         return num // base
#     if upper:
#         return num // base + base
#     else:
#         return num // base
def roundto(num, base, upper=True):
    if num % base == 0:
        return num
    if upper:
        return (num // base + 1) * base
    else:
        return (num // base) * base
