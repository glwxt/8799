import json
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from datetime import date
from decimal import Decimal
from asia_flows import hk_parse,kr_parse,shares_parse,nav_parse,proxy_value,candidate_days

D=date(2026,11,27)
def hk_payload(day="27/11/2026",omit=False):
    sections=[]
    for name,nums in [("SSE Southbound",["73,375.60","37,284.19","36,091.41"]),("SZSE Southbound",["36,459.43","19,926.61","16,532.82"])]:
        sections.append({"market":name,"date":day,"content":[{"table":{"schema":[["Total Turnover","Buy Turnover","Sell Turnover"]],"tr":[{"td":[[x] for x in nums]}]}}]})
    return ("tabData = "+json.dumps(sections[:1] if omit else sections)+";").encode()
def kr_payload():
    # Synthetic response shape; sum anchored to the project's actual November 27 foreign totals.
    def r(label,buy,sell):
        return {"INVST_TP_NM":label,"BID_TRDVAL":str(buy),"ASK_TRDVAL":str(sell),"NETBID_TRDVAL":str(buy-sell)}
    return {"output":[r("외국인",5052454756641,3889998977772),r("기타외국인",1,1),r("외국인 합계",5052454756642,3889998977773),r("전체",9000000000000,9000000000000)]}
class Tests(unittest.TestCase):
    def test_hong_kong(self):
        buy,sell,channels=hk_parse(hk_payload(),D)
        self.assertEqual(buy-sell,Decimal("4586.57"))
        self.assertEqual(len(channels),2)
    def test_hk_missing_channel_or_wrong_date(self):
        for raw in (hk_payload(omit=True),hk_payload(day="26/11/2026")):
            with self.assertRaises(ValueError): hk_parse(raw,D)
    def test_kr(self):
        self.assertEqual(kr_parse(json.dumps(kr_payload()).encode(),D)[2],Decimal("1162455778869"))
    def test_kr_no_trade_or_mismatch(self):
        p=kr_payload();p["output"][-1].update(BID_TRDVAL="0",ASK_TRDVAL="0")
        with self.assertRaises(ValueError): kr_parse(json.dumps(p).encode(),D)
        p=kr_payload();p["output"][2]["NETBID_TRDVAL"]="0"
        with self.assertRaises(ValueError): kr_parse(json.dumps(p).encode(),D)
    def test_sse_shares_nav(self):
        d=date(2026,12,18)
        raw=json.dumps({"result":[{"SEC_CODE":"510300","STAT_DATE":"2026-12-18","TOT_VOL":"6349008.77"}]}).encode()
        self.assertEqual(shares_parse(raw,d),Decimal("63490087700"))
        nav=nav_parse("<h1>510300 单位净值</h1><table><tr><td>2026/12/18</td><td>4.0694</td><td>1.8360</td></tr><tr><td>2026/12/17</td><td>4.0685</td><td>1.8356</td></tr></table>".encode())
        self.assertEqual(nav[d],Decimal("4.0694"))
        v=proxy_value(Decimal("60721687700"),Decimal("63490087700"),Decimal("4.0685"),nav[d])
        self.assertEqual(v,Decimal("11265726960.0000"))
    def test_sse_wrong_date_and_split_guard(self):
        raw=json.dumps({"result":[{"SEC_CODE":"510300","STAT_DATE":"2026-12-17","TOT_VOL":"1"}]}).encode()
        with self.assertRaises(ValueError): shares_parse(raw,date(2026,12,18))
        with self.assertRaises(ValueError): proxy_value(Decimal(10),Decimal(20),Decimal(4),Decimal(2))
    def test_weekends_not_observations(self):
        self.assertEqual(candidate_days(date(2026,12,21))[0],date(2026,12,18))

if __name__=="__main__":unittest.main()
