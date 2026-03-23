import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def align_product_xml_ids():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Mapping: XML ID Name -> Primary Template ID to Keep
        align_map = {
            'product_coal_grade_a_coarse': 173,
            'product_coal_grade_a_fine': 174,
            'product_clean_coal_g2_coarse': 175,
            'product_clean_coal_g2_fine': 176,
        }
        
        module = 'coal_operations_community'
        
        print("--- Aligning Product XML IDs to Prevent Duplicates ---")
        
        for xml_name, primary_id in align_map.items():
            print(f"\nProcessing {xml_name} -> Template {primary_id}...")
            
            # 1. Find the current mapping
            data = env['ir.model.data'].search([
                ('module', '=', module),
                ('name', '=', xml_name),
                ('model', '=', 'product.template')
            ])
            
            if data:
                old_res_id = data.res_id
                if old_res_id != primary_id:
                    print(f"  Updating mapping from {old_res_id} to {primary_id}")
                    # Update ir.model.data
                    data.write({'res_id': primary_id})
                    
                    # 2. Delete the redundant record (if it exists)
                    redundant = env['product.template'].browse(old_res_id)
                    if redundant.exists() and redundant.id != primary_id:
                        print(f"  Deleting redundant template {redundant.id} ({redundant.name})...")
                        # Delete template also deletes variant for non-variant products
                        redundant.unlink()
            else:
                # Create the mapping if it somehow doesn't exist
                print(f"  Creating new mapping for {xml_name} to {primary_id}")
                env['ir.model.data'].create({
                    'module': module,
                    'name': xml_name,
                    'model': 'product.template',
                    'res_id': primary_id,
                    'noupdate': True
                })

            # 3. Ensure primary is active
            p_tmpl = env['product.template'].browse(primary_id)
            if p_tmpl.exists():
                p_tmpl.write({'active': True})
                # Set variant active too
                p_tmpl.product_variant_ids.write({'active': True})
                print(f"  Record {primary_id} ({p_tmpl.name}) is now Active and Linked.")

        cr.commit()
        print("\n--- Alignment Complete! No more duplicates should appear on upgrade. ---")

if __name__ == "__main__":
    align_product_xml_ids()
