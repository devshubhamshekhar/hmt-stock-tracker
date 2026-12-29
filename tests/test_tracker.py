import unittest
from scrapers.sources import money,official_status
from scrapers.tracker import merge

def row(status,id="x",source="hmtwatches.in"):
    return {"id":id,"source":source,"status":status,"name":"Test watch"}

class StockTests(unittest.TestCase):
    def test_money(self): self.assertEqual(money("₹11,599"),11599)
    def test_positive_stock_needs_quantity(self):
        self.assertEqual(official_status({"cart":True,"qty":"12"}),"candidate")
        self.assertEqual(official_status({"cart":True,"qty":"0"}),"unknown")
    def test_out_overrides_cart(self): self.assertEqual(official_status({"cart":True,"qty":"12","out":True}),"out_of_stock")
    def test_newly_available(self): self.assertEqual(len(merge([row("out_of_stock")],[row("in_stock")],"hmtwatches.in",True,"now")[1]),1)
    def test_duplicate(self): self.assertFalse(merge([row("in_stock")],[row("in_stock")],"hmtwatches.in",True,"now")[1])
    def test_unknown_preserves_baseline(self):
        products,_=merge([row("in_stock")],[row("unknown")],"hmtwatches.in",True,"now")
        self.assertFalse(merge(products,[row("in_stock")],"hmtwatches.in",True,"later")[1])
    def test_partial_does_not_mark_out(self):
        result,_=merge([row("in_stock")],[],"hmtwatches.in",False,"now")
        self.assertTrue(result[0]["stale"])
        self.assertEqual(result[0]["status"],"in_stock")
    def test_complete_store_absence(self):
        result,_=merge([row("in_stock",source="hmtwatches.store")],[],"hmtwatches.store",True,"now")
        self.assertEqual(result[0]["status"],"out_of_stock")
    def test_source_isolation(self):
        result,_=merge([row("in_stock")],[],"hmtwatches.store",True,"now")
        self.assertEqual(result[0]["status"],"in_stock")
if __name__=="__main__":unittest.main()
