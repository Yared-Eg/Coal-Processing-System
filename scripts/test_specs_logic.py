# -*- coding: utf-8 -*-
from odoo import api, fields, models

def test_specs(env):
    rec = env['coal.lab.analysis'].browse(52)
    print(f"Testing for {rec.name}, Product: {rec.product_id.display_name}")
    print(f"Analysis Category: {rec.analysis_category}")
    
    # 1. Base Defaults
    min_gcv = 2800; max_moisture = 14.0; max_ash = 39.0; max_vm = 29.0; max_sulphur = 2.0
    
    # 2. Hardcoded Grade Logic
    if rec.analysis_category == 'production' and rec.product_id:
        code = (rec.product_id.default_code or '').upper()
        print(f"Code: {code}")
        if 'GRADE-A' in code:
            print("Matched GRADE-A")
            min_gcv = 5500; max_ash = 20.0; max_moisture = 16.0; max_vm = 40.0; max_sulphur = 1.0
            
    # 3. Master Data Lookup
    if rec.product_id:
        tmpl_id = rec.product_id.product_tmpl_id.id
        print(f"Searching specs for template: {tmpl_id}")
        specs = env['coal.quality.spec'].search([('product_id', '=', tmpl_id)])
        print(f"Found {len(specs)} specs")
        for spec in specs:
            print(f"Spec: {spec.parameter} = {spec.min_value}/{spec.max_value}")
            if spec.parameter == 'gcv' and spec.min_value > 0:
                min_gcv = spec.min_value
                
    print(f"Final min_gcv expected: {min_gcv}")

if __name__ == "__main__":
    # This is meant to be run via odoo-bin shell
    pass
