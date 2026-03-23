"""
FINAL VERIFICATION: Check all integration points are working
"""
import sys
sys.path.append(r"c:\Program Files\Odoo 19.0.20260201\server")

import odoo
import odoo.tools.config
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def verify():
    conf_path = r"c:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    db_name = "Coal_pro"
    
    odoo.tools.config.parse_config(['-c', conf_path])
    registry = Registry.new(db_name)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        print("=" * 60)
        print("VERIFICATION REPORT")
        print("=" * 60)
        
        # 1. Check fields exist in ORM
        print("\n1. FIELD REGISTRATION CHECK:")
        MrpProduction = env['mrp.production']
        fields_to_check = [
            'x_qc_state', 'x_qc_state_coarse', 'x_qc_state_fine',
            'x_output_coarse_gross', 'x_output_coarse_tare', 'x_output_coarse_qty',
            'x_output_fine_gross', 'x_output_fine_tare', 'x_output_fine_qty',
        ]
        for field_name in fields_to_check:
            exists = field_name in MrpProduction._fields
            status = "OK" if exists else "MISSING"
            print(f"  [{status}] mrp.production.{field_name}")
        
        # 2. Check MO data
        print("\n2. MANUFACTURING ORDER STATUS:")
        mos = env['mrp.production'].search([], order='id desc', limit=5)
        for mo in mos:
            print(f"  {mo.name}: State={mo.state}, QC={mo.x_qc_state}, Coarse={mo.x_qc_state_coarse}, Fine={mo.x_qc_state_fine}")
        
        # 3. Check views
        print("\n3. VIEW INTEGRITY CHECK:")
        views_to_check = [
            ('view_mrp_production_form_coal', 'mrp.production'),
            ('view_mrp_production_tree_coal', 'mrp.production'),
            ('view_mrp_production_search_coal', 'mrp.production'),
        ]
        for xmlid, model in views_to_check:
            full_xmlid = f'coal_operations_community.{xmlid}'
            try:
                view = env.ref(full_xmlid)
                # Try to validate the view
                view._check_xml()
                print(f"  [OK] {full_xmlid} (id={view.id})")
            except Exception as e:
                print(f"  [ERROR] {full_xmlid}: {e}")
        
        # 4. Check lab analysis approval chain
        print("\n4. LAB ANALYSIS -> MO LINKAGE:")
        analyses = env['coal.lab.analysis'].search([
            ('state', '=', 'approved'),
            ('sample_id.sample_category', '=', 'production'),
        ], limit=5, order='id desc')
        for a in analyses:
            mo_name = a.sample_id.mo_id.name if a.sample_id and a.sample_id.mo_id else 'NO MO'
            print(f"  {a.name}: Result={a.agreement_result or a.result}, SampleType={a.sample_id.sample_type}, MO={mo_name}")
        
        # 5. Check stock locations
        print("\n5. STOCK LOCATIONS:")
        key_locations = [
            'location_quarantine', 'location_raw_qc', 'location_wip_storage',
        ]
        for loc_xmlid in key_locations:
            full_xmlid = f'coal_operations_community.{loc_xmlid}'
            try:
                loc = env.ref(full_xmlid)
                print(f"  [OK] {loc.complete_name} (id={loc.id}, usage={loc.usage})")
            except Exception as e:
                print(f"  [MISSING] {full_xmlid}: {e}")
        
        print("\n" + "=" * 60)
        print("VERIFICATION COMPLETE")
        print("=" * 60)

if __name__ == '__main__':
    verify()
