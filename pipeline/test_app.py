import os
from streamlit.testing.v1 import AppTest
os.chdir(os.path.dirname(os.path.abspath(__file__)))
at = AppTest.from_file("app.py", default_timeout=240).run()
print("exceptions:", [e.value for e in at.exception])
print("metrics:", [(m.label, m.value) for m in at.metric])
print("caption:", [c.value for c in at.caption])
print("tabs:", len(at.tabs), "| dataframes:", len(at.dataframe), "| success:", [s.value for s in at.success])
sl = at.select_slider[0]
sl.set_value(sorted(sl.options)[4]).run()
print("apres slider ->", sl.options[4] if sl.options else None, [e.value for e in at.exception], [(m.label, m.value) for m in at.metric][4:])
