import re,sys
t=open(sys.argv[1]).read()
for m in re.finditer(r"\[unconnected_items\].*?\n.*?\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): (.*?)\n\s+@\(([\d.]+) mm, ([\d.]+) mm\): (.*?)\n",t):
    x1,y1,a,x2,y2,b=m.groups()
    print("(%.1f,%.1f) %s  <->  (%.1f,%.1f) %s"%(float(x1)-100,100-float(y1),a[:45],float(x2)-100,100-float(y2),b[:45]))
