import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TMP=tempfile.mkdtemp(prefix='purifylog_db_test_')
os.environ['PURIFYLOG_DATA_DIR']=TMP
sys.path.insert(0,str(ROOT))
import db

class DBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Another test module may have imported db first; point it at this
        # module's temporary folder explicitly, never at the app's data folder.
        cls._old = db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR
        db.DATA_DIR = Path(TMP)
        db.DB_PATH = db.DATA_DIR / "purifylog.sqlite"
        db.IMPORT_DIR = db.DATA_DIR / "imports"
        db.init_db()

    @classmethod
    def tearDownClass(cls):
        db.DATA_DIR, db.DB_PATH, db.IMPORT_DIR = cls._old

    def test_relational_lineage(self):
        c=db.create_construct({'internal_id':'TST001','target_name':'Test protein','physical_stocks':[{'stock_type':'Plasmid DNA','label':'DNA1','location':{'storage_unit':'-20°C freezer','box':'DNA','position':'A1'}}]})
        p=db.create_plate({'construct_id':c['id'],'host':'BL21(DE3)','medium':'LB agar','antibiotics':[{'name':'Kanamycin','concentration':50,'unit':'µg/mL'}],'location':{'storage_unit':'4°C fridge','shelf_rack':'Shelf 1'}})
        e=db.create_expression({'construct_id':c['id'],'source_type':'Plate / colony','source_plate_id':p['id'],'starter_cultures':[{'source':'Plate / colony','host':'BL21(DE3)','medium':'LB','volume_ml':50,'inoculum_used_ml':5}], 'host':'BL21(DE3)','medium':'TB','culture_volume_l':2,'antibiotics':[{'name':'Kanamycin','concentration':50,'unit':'µg/mL'},{'name':'Chloramphenicol','concentration':34,'unit':'µg/mL'}],'pellet_tube_count':2,'pellet_masses_g':[5.1,5.2],'pellet_locations':[{'storage_unit':'-80°C freezer','box':'P','position':'A1'},{'storage_unit':'-80°C freezer','box':'P','position':'A2'}]})
        pur=db.create_purification({'expression_batch_id':e['id'],'starting_material':'Cell pellet'})
        db.create_operation({'purification_id':pur['id'],'operation_type':'Cell lysis','lysis_method':'Sonication','instrument':'Sonics & Materials Vibra-Cell','sonication_amplitude_percent':30})
        state=db.state_payload()
        x=next(x for x in state['expressions'] if x['id']==e['id'])
        self.assertEqual(len(x['antibiotics']),2)
        self.assertEqual(len(x['starter_cultures']),1)
        self.assertEqual(x['pellet_tube_count'],2)
        self.assertEqual(x['pellet_locations'][0]['position'],'A1')

    def test_equipment_is_relational(self):
        state=db.state_payload()
        beck=[x for x in state['equipment_models'] if x['manufacturer']=='Beckman Coulter']
        self.assertTrue(any(x['category']=='Centrifuge' for x in beck))
        self.assertTrue(any(r['name']=='JS-4.750' for r in state['rotor_models']))

    def test_lab_setup_instances_and_inventory_moves(self):
        state=db.state_payload()
        beck=next(x for x in state['manufacturers'] if x['name']=='Beckman Coulter')
        centrifuge_cat=next(x for x in state['equipment_categories'] if x['name']=='Centrifuge')
        model=db.create_equipment_model({'manufacturer_id':beck['id'],'category_id':centrifuge_cat['id'],'model_name':'Test Centrifuge Model'})
        inst=db.create_equipment_instance({'equipment_model_id':model['id'],'display_name':'Test Centrifuge 1','asset_tag':'TC-001','location':{'site':'Test Lab','storage_unit':'Room 1'}})
        state=db.state_payload()
        self.assertTrue(any(x['id']==inst['id'] and x['category']=='Centrifuge' for x in state['equipment_instances']))

        c=db.create_construct({'internal_id':'MOVE001','target_name':'Move target','physical_stocks':[{'stock_type':'Plasmid DNA','label':'Tube','location':{'site':'Test Lab','storage_unit':'-20°C freezer','box':'A','position':'A1'}}]})
        state=db.state_payload()
        sample=next(x for x in state['physical_samples'] if x['construct_id']==c['id'] and x['sample_type']=='Plasmid DNA')
        db.move_physical_sample(sample['id'],{'site':'Test Lab','storage_unit':'-20°C freezer','box':'B','position':'B2'},'Reorganised')
        state=db.state_payload()
        moved=next(x for x in state['physical_samples'] if x['id']==sample['id'])
        self.assertEqual(moved['location']['box'],'B')
        self.assertGreaterEqual(len(moved['location_history']),2)

    def test_pool_multiple_aliquots(self):
        c=db.create_construct({'internal_id':'ALI001','target_name':'Aliquot target'})
        e=db.create_expression({'construct_id':c['id'],'host':'BL21(DE3)','medium':'LB'})
        pur=db.create_purification({'expression_batch_id':e['id'],'starting_material':'Cell pellet'})
        pool=db.create_pool({'purification_id':pur['id'],'label':'SEC peak','volume_ml':2.0,'concentration_mg_ml':5.0,'aliquots':[
            {'label':'Tube 1','volume_ml':1.0,'location':{'storage_unit':'-80°C freezer','box':'SEC','position':'A1'}},
            {'label':'Tube 2','volume_ml':1.0,'location':{'storage_unit':'-80°C freezer','box':'SEC','position':'A2'}}
        ]})
        state=db.state_payload()
        rec=next(x for x in state['pools'] if x['id']==pool['id'])
        self.assertEqual(len(rec['aliquots']),2)
        self.assertEqual(rec['aliquots'][1]['location']['position'],'A2')

    def test_fplc_method_and_run_segments(self):
        c=db.create_construct({'internal_id':'FPLC01','target_name':'FPLC target'})
        e=db.create_expression({'construct_id':c['id'],'host':'BL21(DE3)','medium':'TB'})
        pur=db.create_purification({'expression_batch_id':e['id'],'starting_material':'Lysate'})
        op=db.create_operation({
            'purification_id':pur['id'],'operation_type':'FPLC chromatography','fplc_system':'Cytiva ÄKTA Pure','fplc_technique':'Affinity',
            'column_name':'HisTrap HP, 5 ml','column_manufacturer':'Cytiva','column_volume_ml':5,'flow_rate_ml_min':5,
            'fplc_method':{'method_name':'Manual test method','entry_mode':'manual-first','detail_level':'detailed','phases':[
                {'type':'Method Settings','name':'Method Settings','source':'manual'},
                {'type':'Equilibration','name':'Equilibration','source':'manual','volume':3,'unit':'CV'},
                {'type':'Elution','name':'Elution','source':'manual','elution_mode':'Linear gradient','gradient_segments':[{'type':'Linear','start_percent_b':0,'target_percent_b':100,'length_value':20,'length_unit':'CV'}]}
            ]},
            'fplc_run_segments':[{'filename':'manual','segment_role':'Primary execution','execution_status':'Completed','pause_count':0,'events':[{'event_type':'Manual note','description':'Test'}]}]
        })
        state=db.state_payload(); rec=next(x for x in state['operations'] if x['id']==op['id'])
        self.assertEqual(rec['fplc_method']['method_name'],'Manual test method')
        self.assertEqual(len(rec['fplc_method']['phases']),3)
        self.assertEqual(len(rec['fplc_run_segments']),1)

if __name__=='__main__': unittest.main()
