# Python 2.7 yoksa: python3 -B tools/run_phase_ab_py3.py [unittest argumanlari]
import sys,os,re
_args=sys.argv[1:]
A=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); src=open(A+'/build/crash-trace-20261219/derleyici_py3_uyarlamasi.py').read()
MS=A+'/module_system'
pre=src.split("\ng={'__name__'")[0].replace("step=sys.argv[2] if len(sys.argv)>2 else None","step='x'").replace("MS=os.path.abspath(sys.argv[1])","MS=%r"%MS)
pre=pre.replace("sys.stdout.reconfigure(encoding='latin-1',errors='replace')","")
exec(compile(pre,'shim','exec'),globals())
p=A+'/tools/test_coop_phase_ab.py'; sys.path.insert(0,MS)
code=conv(p).decode('utf-8')
sys.argv=[p]+_args
m=types.ModuleType('__main__'); m.__file__=p; sys.modules['__main__']=m
exec(compile(code,p,'exec'),m.__dict__)
