QUICK_SORT="quick"
GNOME_SORT="gnome"
SORT_METHODS=(QUICK_SORT,GNOME_SORT)
SORT_NAMES={QUICK_SORT:"Quick Sort",GNOME_SORT:"Gnome Sort"}

def identity(value):
    return value

def default_cmp(first,second):
    if first<second:
        return -1
    if first>second:
        return 1
    return 0

def compare(first,second,key,cmp,reverse):
    result=cmp(key(first),key(second))
    if reverse:
        return -result
    return result

def quick_sort(items,key,cmp,reverse):
    if len(items)<=1:
        return items[:]
    pivot=items[len(items)//2]
    before=[]
    equal=[]
    after=[]
    for item in items:
        result=compare(item,pivot,key,cmp,reverse)
        if result<0:
            before.append(item)
        elif result>0:
            after.append(item)
        else:
            equal.append(item)
    return quick_sort(before,key,cmp,reverse)+equal+quick_sort(after,key,cmp,reverse)

def gnome_sort(items,key,cmp,reverse):
    result=items[:]
    position=0
    while position<len(result):
        if position==0 or compare(result[position-1],result[position],key,cmp,reverse)<=0:
            position+=1
        else:
            result[position],result[position-1]=result[position-1],result[position]
            position-=1
    return result

def sort(items,key=None,reverse=False,cmp=None,method=QUICK_SORT):
    if key is None:
        key=identity
    if cmp is None:
        cmp=default_cmp
    if method==QUICK_SORT:
        return quick_sort(items,key,cmp,reverse)
    if method==GNOME_SORT:
        return gnome_sort(items,key,cmp,reverse)
    raise ValueError("Metoda de sortare trebuie să fie 'quick' sau 'gnome'")