
import logging
from odoo import api, SUPERUSER_ID

def check_fields(env):
    try:
        model = env['stock.move']
        fields = model._fields.keys()
        print(f"FIELDS FOR stock.move: {sorted(list(fields))}")
    except Exception as e:
        print(f"ERROR: {str(e)}")

if __name__ == '__main__':
    check_fields(env)
