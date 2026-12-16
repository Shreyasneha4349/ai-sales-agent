"""Create synthetic demo leads for screenshots and walkthroughs. Run once."""
from app import database as db

db.init_db()
if not db.list_leads():
    for lead in [
      {'name':'Maya Chen','email':'maya@example.test','company':'BrightPath Studio','budget':50,'need':'pipeline analytics and team reporting','timeline':'This month','consent':True},
      {'name':'Jordan Lee','email':'jordan@example.test','company':'Orbit Works','budget':20,'need':'simple contact management','timeline':'Just researching','consent':True},
      {'name':'Sam Rivera','email':'sam@example.test','company':'Fieldnote Labs','budget':100,'need':'API access and configurable workflows','timeline':'This week','consent':True}
    ]: db.create_lead(lead)
    print('Created 3 synthetic demo leads.')
else: print('Database already contains leads; no changes made.')
