import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from xhs import parse  # noqa: E402

CARD_XML = """
<XCUIElementTypeApplication label="小红书" x="0" y="0" width="414" height="896">
  <XCUIElementTypeCell x="5" y="189" width="200" height="359" label="">
    <XCUIElementTypeOther x="5" y="189" width="200" height="359" label="">
      <XCUIElementTypeImage x="5" y="189" width="200" height="266" label=""/>
      <XCUIElementTypeStaticText label="测试笔记标题一段文字" x="15" y="465" width="180" height="40"/>
      <XCUIElementTypeStaticText label="测试作者" x="45" y="514" width="102" height="18"/>
      <XCUIElementTypeButton label="1234" x="151" y="522" width="44" height="16"/>
      <XCUIElementTypeStaticText label="10-19" x="45" y="532" width="102" height="14"/>
    </XCUIElementTypeOther>
  </XCUIElementTypeCell>
</XCUIElementTypeApplication>
"""

DETAIL_XML = """
<XCUIElementTypeApplication label="小红书" x="0" y="0" width="414" height="896">
  <XCUIElementTypeStaticText label="测试作者" x="92" y="67" width="79" height="18"/>
  <XCUIElementTypeOther label="笔记正文" value="标题&#10;正文内容" x="16" y="681" width="382" height="109"/>
  <XCUIElementTypeStaticText label="10月19日" x="16" y="401" width="51" height="18"/>
  <XCUIElementTypeButton label="共 75 条评论" x="16" y="450" width="96" height="20"/>
  <XCUIElementTypeButton label="点赞" value="321" x="191" y="816" width="60" height="36"/>
  <XCUIElementTypeButton label="收藏" value="93" x="261" y="816" width="68" height="36"/>
  <XCUIElementTypeButton label="评论" value="75" x="339" y="816" width="60" height="36"/>
</XCUIElementTypeApplication>
"""

PROFILE_XML = """
<XCUIElementTypeApplication label="小红书" x="0" y="0" width="414" height="896">
  <XCUIElementTypeStaticText label="小红书号：abc123" x="10" y="10" width="100" height="18"/>
  <XCUIElementTypeStaticText label="IP：广东" x="10" y="40" width="60" height="18"/>
  <XCUIElementTypeStaticText label="粉丝" x="10" y="70" width="30" height="18"/>
</XCUIElementTypeApplication>
"""


class ParseTest(unittest.TestCase):
    def test_cards(self):
        root = parse.parse_source(CARD_XML)
        cards = parse.parse_cards(root)
        self.assertEqual(len(cards), 1)
        c = cards[0]
        self.assertEqual(c["title"], "测试笔记标题一段文字")
        self.assertEqual(c["author"], "测试作者")
        self.assertEqual(c["likes"], "1234")
        self.assertEqual(c["date"], "10-19")
        self.assertEqual(c["rect"], [5.0, 189.0, 200.0, 359.0])
        self.assertAlmostEqual(c["cx"], 105.0)

    def test_detail(self):
        d = parse.parse_note_detail(parse.parse_source(DETAIL_XML))
        self.assertEqual(d["author"], "测试作者")
        self.assertEqual(d["body"], "标题\n正文内容")
        self.assertEqual(d["点赞"], "321")
        self.assertEqual(d["收藏"], "93")
        self.assertEqual(d["评论"], "75")
        self.assertEqual(d["date"], "10月19日")
        self.assertEqual(d["comment_count"], "75")

    def test_profile(self):
        p = parse.parse_profile(parse.parse_source(PROFILE_XML))
        self.assertEqual(p["xhs_id"], "abc123")
        self.assertEqual(p["ip"], "广东")

    def test_empty_source(self):
        with self.assertRaises(Exception):
            parse.parse_source("")


if __name__ == "__main__":
    unittest.main()
