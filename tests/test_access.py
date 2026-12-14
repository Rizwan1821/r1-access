import subprocess,sys,tempfile,unittest
from pathlib import Path
from access.markup import contrast
from access.audit import analyze
from access.store import Store
from access.report import render
def scan(body):
    return analyze(('<html lang="en"><body>'+body+'</body></html>').encode())
class Checks(unittest.TestCase):
    def test_controlled_fixtures(self):
        a=analyze(Path("examples/baseline.html").read_bytes());b=analyze(Path("examples/revision.html").read_bytes())
        self.assertEqual({x["rule"] for x in a["findings"].values()},{"heading-gap","script-lang","image-alt","control-name","contrast"})
        self.assertEqual({x["rule"] for x in b["findings"].values()},{"contrast"})
    def test_document_and_image_alt(self):
        self.assertIn("page-lang|/html[1]",analyze(b"<html><body></body></html>")["findings"])
        self.assertFalse(scan('<img alt="">')["findings"])
        self.assertTrue(scan("<img>")["findings"])
    def test_label_sources(self):
        for html in ['<label for=x>Room</label><input id=x>','<button aria-label=Save></button>',
                     '<label>Room <input></label>','<button><img alt="Save"></button>',
                     '<span id=label>Next</span><a href="#" aria-labelledby=label></a>']:
            with self.subTest(html=html):self.assertFalse(scan(html)["findings"])
    def test_label_targets(self):
        cases = [
            ('<label for=b>Other<input id=a></label><input id=b>', {'#a'}),
            ('<label for="">Room<input id=a></label>', {'#a'}),
            ('<label for=x>Room</label><input id=x><input id=x>', {'/html[1]/body[1]/input[2]'}),
            ('<label for=x>Room</label><div id=x></div><input id=x>', {'/html[1]/body[1]/input[1]'}),
            ('<label>Room <span><input id=a></span><input id=b></label>', {'#b'}),
            ('<label>Room <input type=hidden><input id=a></label>', set()),
            ('<label for=a>Room <input id=a></label>', set()),
            ('<label for=x>Go</label><a id=x href="/"></a>', {'#x'}),
        ]
        for html, expected in cases:
            with self.subTest(html=html):
                findings = scan(html)["findings"].values()
                self.assertEqual({f["location"] for f in findings if f["rule"] == "control-name"}, expected)

    def test_ignores_hidden_and_templates(self):
        self.assertFalse(scan('<template><button></button></template><div hidden><img></div>')["findings"])
    def test_duplicate_ids_do_not_overwrite(self):
        report=scan("<button id=x></button><button id=x></button>")
        self.assertEqual(len(report["findings"]),4)
    def test_tab_order_and_region_language(self):
        self.assertEqual(len(scan('<p tabindex="2">తెలుగు మాటలు</p>')["findings"]),2)
        self.assertFalse(scan('<p lang="te-IN">తెలుగు మాటలు</p><p lang="mr">मराठी शब्द</p>')["findings"])
    def test_inline_pair_and_boundaries(self):
        self.assertAlmostEqual(contrast("#FFF","#000"),21)
        self.assertAlmostEqual(contrast("#abc","#aabbcc"),1)
        self.assertEqual(scan('<p style="color:#fff">Text</p>')["colour_pairs"],0)
        self.assertEqual(scan('<p style="color:#111;background-color:#fff">Text</p>')["colour_pairs"],1)
    def test_input_limits(self):
        for body in [b"",b"\xff",b"x"*1048577,b"<div>"*83,b"<img>"*12001]:
            with self.assertRaises(ValueError):analyze(body)
class Regression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.file=Path(self.tmp.name)/"db";self.s=Store(self.file);self.addCleanup(self.s.db.close)
        self.a=Path("examples/baseline.html").read_bytes();self.b=Path("examples/revision.html").read_bytes()
    def test_revisions_and_prior_audit_stability(self):
        start=self.s.scan("events",self.a);new=self.s.scan("events",self.b)
        r=self.s.get(new);self.assertEqual([len(r[k]) for k in ["introduced","persistent","absent"]],[0,1,4])
        self.assertEqual(len(self.s.get(start)["introduced"]),5)
    def test_manual_observations_never_carry_forward(self):
        first=self.s.scan("events",self.a);self.s.record(first,"keyboard","blocked","Synthetic checklist test.")
        self.assertTrue(self.s.get(first)["manual"]);second=self.s.scan("events",self.b);self.assertFalse(self.s.get(second)["manual"])
        self.assertEqual(self.s.scan("events",self.b),second)
    def test_page_keys_independent(self):
        self.s.scan("first",self.a);second=self.s.scan("other",self.b)
        self.assertIsNone(self.s.get(second)["previous"])
    def test_report_inert_and_manual_escaped(self):
        first=self.s.scan("events",self.a);self.s.record(first,"speech","blocked","<b>Only a note</b>")
        txt=render(self.s.get(first))
        self.assertIn("&lt;b&gt;Only",txt);self.assertNotIn("<script",txt);self.assertNotIn("src=",txt)
    def test_source_text_omitted(self):
        r=scan("<p>private string 382</p>")
        self.assertNotIn("private string",str(r))
    def test_cli_gate_and_unreadable_input(self):
        cmd=[sys.executable,"-m","access","--db",str(self.file),"scan","demo"]
        for name,exitcode in [("examples/baseline.html",1),("examples/revision.html",0),("missing.html",2)]:
            self.assertEqual(subprocess.run(cmd+[name,"--fail-new-high"],capture_output=True).returncode,exitcode)
    def test_stable_explicit_id_when_line_changes(self):
        self.s.scan("one",b'<html lang=en><img id=photo></html>')
        second=self.s.scan("one",b'<html lang=en>\n\n<img id=photo></html>')
        self.assertEqual(self.s.get(second)["persistent"],["image-alt|#photo"])
