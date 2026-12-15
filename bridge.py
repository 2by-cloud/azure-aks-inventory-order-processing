product='P-001'
def change(q, key=None):
    global last
    last=SimpleNamespace(product_id=product,delta=q,event_id=key or str(uuid4()))
    update_inventory(last)
def submit(q):
    return create_order(SimpleNamespace(product_id=product,quantity=q))['order_id']
def reserve(oid):
    with closing(sqlite3.connect(db_path)) as db:
        return process_order(db,oid)
def state():
    with closing(sqlite3.connect(db_path)) as db:
        return json.dumps([get_inventory(product)['stock'],db.execute('SELECT id, quantity, status FROM orders ORDER BY rowid DESC').fetchall()])
def reset():
    with closing(sqlite3.connect(db_path)) as db,db:
        for table in ('outbox','order_keys','orders','inventory_events','inventory'):
            db.execute('DELETE FROM '+table)
    change(1)
reset()
