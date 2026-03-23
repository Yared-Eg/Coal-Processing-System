
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def verify_deletion():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    targets = [
        'WH/FGR/00006', 'WH/FGR/00007', 'WH/FGR/00010', 'WH/FGR/00011', 
        'WH/FGR/00013', 'WH/FGR/00015', 'WH/FGR/00014', 'WH/FGR/00017', 
        'WH/FGR/00016', 'WH/FGR/00019', 'WH/FGR/00018', 'WH/FGR/00020'
    ]
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        pickings = env['stock.picking'].search([('name', 'in', targets)])
        if pickings:
            print(f"Still found {len(pickings)} pickings: {[p.name for p in pickings]}")
        else:
            print("Verified: All 12 targeted pickings are DELETED.")
            
        # Also check for any other pickings linked to "DO NOT USE" locations
        do_not_use_locs = env['stock.location'].search([('name', 'ilike', 'DO NOT USE')])
        if do_not_use_locs:
            print(f"Found {len(do_not_use_locs)} 'DO NOT USE' locations.")
            linked_pickings = env['stock.picking'].search([
                '|', ('location_id', 'in', do_not_use_locs.ids),
                ('location_dest_id', 'in', do_not_use_locs.ids)
            ])
            if linked_pickings:
                print(f"Found {len(linked_pickings)} other pickings linked to these locations.")
                for p in linked_pickings:
                    print(f"  - {p.name} ({p.state}) | {p.location_id.name} -> {p.location_dest_id.name}")
            else:
                print("No other pickings linked to 'DO NOT USE' locations.")

if __name__ == "__main__":
    verify_deletion()
