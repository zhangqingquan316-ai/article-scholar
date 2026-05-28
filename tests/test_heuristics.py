import re
import unittest
import tempfile
from pathlib import Path


from article_scholar.biblio import parse_numeric_references, select_relevant_references, slice_references_tail
from article_scholar.chapter_title_zh import format_chapter_title, translate_section_title
from article_scholar.intro_citations import build_intro_citation_briefs
from article_scholar.theorem_extract import build_core_theorem_briefs, extract_named_blocks
from article_scholar.tex_postprocess import postprocess_report_tex
from article_scholar.output_naming import resolve_output_package
from article_scholar.figures_extract import parse_figure_captions
from article_scholar.deep_report import write_deep_report
from article_scholar.normalize import expand_glued_section_headings
from article_scholar.segment import build_chapters_bundle


class GlueSplitTests(unittest.TestCase):
    def test_expand_glued_numbered_heading(self):
        glued = (
            "Abstract: xxx.\n\nKeywords: demo 1 Introduction Intro body line.\n\n"
            "2 Methods Methodology text longer than heuristic minimum chars.\n\n"
            "References\n[1] A. Tester."
        )
        fixed = expand_glued_section_headings(glued)
        self.assertRegex(fixed, r"Keywords: demo\s*\n1 Introduction")
        self.assertRegex(fixed, r"Intro body line\.\s*\n2 Methods")


class BiblioSliceTests(unittest.TestCase):
    def test_tail_split(self):
        fluff = "".join([f"Preamble fluff line {i} with filler text xyz.\n" for i in range(120)])
        text = (
            fluff
            + "\nAbstract: Tiny.\nKeywords: demo\n\n1 Introduction\nAAA line.\n\n2 Methods\nBBB line.\n\n"
            + "References\n[1] A. Tester. Fixtures. Proc. Workshops 3026.\n"
        )
        rf = slice_references_tail(text)
        self.assertIsNotNone(rf.references_raw)
        self.assertIn("[1]", rf.references_raw)
        self.assertNotIn("[1]", rf.main_text_before)
        self.assertIn("Introduction", rf.main_text_before)

    def test_select_relevant_references_from_intro_citations(self):
        refs = (
            "References\n"
            "[1] First Author. Early cited work.\n"
            "[2] Second Author. Also cited work.\n"
            "[3] Third Author. Uncited fallback work.\n"
        )
        parsed = parse_numeric_references(refs)
        self.assertEqual([p.label for p in parsed], ["1", "2", "3"])

        chosen = select_relevant_references(refs, "Intro cites [2, 1] before the rest.", max_items=2)
        self.assertEqual([c["reference_text"][:3] for c in chosen], ["[2]", "[1]"])


class OutlineTests(unittest.TestCase):
    def test_heuristic_outline(self):
        fluff = "".join([f"Preamble fluff line {i} with filler text xyz.\n" for i in range(25)])
        body = fluff + (
            "\n1 Introduction\n"
            "Sentence one continuation title.\n"
            "Paragraph body content longer than heuristic minimum.\n\n"
            "2 Related Work\n"
            "Paragraph body continuation with enough characters present.\n"
        )
        bundle, audit = build_chapters_bundle(body, excerpt_for_single="fallback")
        self.assertEqual(bundle["mode"], "heuristic_outline")
        ids = [c["chapter_id"] for c in bundle["chapters"]]
        self.assertIn("preamble", ids)
        self.assertIn("sec-1", ids)
        self.assertIn("sec-2", ids)
        self.assertIn("启发式结构", audit)

    def test_heuristic_outline_rejects_section_sentence_and_formula_lines(self):
        body = (
            "1 Introduction\n"
            "The rest of this paper is organized as follows. In Section\n"
            "2 we provide preliminaries and set up the abstract framework.\n"
            "3 we employ smoothers of iterative solvers to derive estimates.\n"
            "2 ≤∥u −uh∥A ≤√c1⟨r, Sar⟩ 1 2 .\n\n"
            "2 Abstract Framework\n"
            "Main text with enough characters for the section body.\n\n"
            "3 Discrete Ambient Space\n"
            "More text with enough characters for the next section body.\n"
        )
        bundle, _audit = build_chapters_bundle(body, excerpt_for_single="fallback")
        titles = [c["title"] for c in bundle["chapters"]]
        self.assertIn("1 引言", titles)
        self.assertIn("2 抽象框架", titles)
        self.assertIn("3 专节内容", titles)
        self.assertFalse(any("we provide" in title or "≤" in title for title in titles))
        self.assertFalse(any(re.search(r"^[0-9]+ [A-Za-z]", t) for t in titles if t != "前文区（题名/元数据摘录）"))


class ChapterTitleZhTests(unittest.TestCase):
    def test_common_headings(self):
        self.assertEqual(translate_section_title("Introduction"), "引言")
        self.assertEqual(translate_section_title("Methods"), "方法")
        self.assertEqual(format_chapter_title("2", "Numerical Experiments"), "2 数值实验")

    def test_already_chinese(self):
        self.assertEqual(translate_section_title("引言与背景"), "引言与背景")


class TexPostprocessTests(unittest.TestCase):
    def test_figure_h_and_float_barrier_in_section_e(self):
        tex = (
            "\\section{A}\n\\begin{figure}\n\\end{figure}\n"
            "\\section{E. x}\n\\subsection{E.1}\n\\begin{figure}\n\\end{figure}\n"
            "text\n\\section{H.}\n"
        )
        out = postprocess_report_tex(tex)
        self.assertIn("\\begin{figure}[H]", out)
        self.assertIn("\\FloatBarrier", out)
        e_only = out[out.find("\\section{E.") : out.find("\\section{H.}")]
        self.assertIn("\\FloatBarrier", e_only)
        self.assertEqual(e_only.count("\\FloatBarrier"), 1)


class OutputPackageTests(unittest.TestCase):
    def test_resolve_output_package_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "outputs"
            pkg = resolve_output_package(root, pdf_slug="My Paper", run_id="abc123")
            self.assertEqual(pkg.stem, "My Paper")
            self.assertEqual(pkg.evidence_json.name, "evidence.json")
            self.assertEqual(pkg.report_md.name, "report.md")
            self.assertEqual(pkg.figures_dir.name, "figures")
            pkg.ensure_dirs()
            pkg.evidence_json.write_text("{}", encoding="utf-8")
            pkg2 = resolve_output_package(root, pdf_slug="My Paper", run_id="xyz")
            self.assertEqual(pkg2.stem, "My Paper_xyz")


class FigureCaptionTests(unittest.TestCase):
    def test_parse_figure_captions(self):
        text = "Figure 3.1: Convergence of error.\nFigure 3.2: Mesh.\n"
        caps = parse_figure_captions(text)
        self.assertEqual(len(caps), 2)
        self.assertEqual(caps[0]["number"], "3.1")


class CoreTheoremTests(unittest.TestCase):
    def test_extract_theorems_and_briefs(self):
        text = (
            "Abstract: x.\n\n"
            "Theorem 2.1. Let A be SPD.\n"
            "Then error is bounded.\n"
            "Proof.\n"
            "By assumption we are done.\n\n"
            "Corollary 2.2. It follows.\n"
        )
        blocks = extract_named_blocks(text)
        self.assertEqual(len(blocks), 2)
        self.assertTrue(blocks[0]["has_proof_in_text"])
        briefs = build_core_theorem_briefs(text)
        self.assertEqual(briefs["count"], 2)
        self.assertIn("可检验主张", briefs["codex_section_note_zh"])


class IntroCitationTests(unittest.TestCase):
    def test_intro_citation_single_and_multiple(self):
        body = (
            "Abstract: Tiny.\n\n1 Introduction\n"
            "We follow [8] for DG estimators and compare with [3,5,8].\n\n"
            "2 Methods\nMore text here with enough characters for segmentation.\n\n"
            "References\n"
            "[3] A. Alpha. Work alpha. 2001.\n"
            "[5] B. Beta. Work beta. 2002.\n"
            "[8] C. Gamma. Work gamma. 2003.\n"
        )
        rf_main = body.split("References")[0]
        refs = "References\n" + body.split("References", 1)[1]
        bundle, _ = build_chapters_bundle(rf_main, excerpt_for_single="fallback")
        briefs = build_intro_citation_briefs(rf_main, bundle, refs)
        self.assertTrue(briefs["has_numeric_cites_in_intro"])
        kinds = {g["kind"] for g in briefs["citation_groups"]}
        self.assertIn("single", kinds)
        self.assertIn("multiple", kinds)
        multi = next(g for g in briefs["citation_groups"] if g["kind"] == "multiple")
        self.assertEqual(multi["labels"], ["3", "5", "8"])


class DeepReportTests(unittest.TestCase):
    def test_write_deep_report_outputs_final_chinese_sections(self):
        report = {
            "meta": {
                "run_id": "testrun",
                "pipeline_version": "mvp-1-heuristic-seg",
                "source_pdf": "runs/testrun/source.pdf",
                "text_layer_pages": 1,
            },
            "A": {
                "content_zh": (
                    "【摘要原文证据；非最终中文翻译】\n"
                    "This work develops user-friendly a posteriori error estimates of finite element methods, based on smoothers of linear iterative solvers.\n"
                    "【Codex 后处理要求】"
                )
            },
            "D": {
                "chapters": [
                    {
                        "chapter_id": "sec-1",
                        "title": "1 Introduction",
                        "content_zh": "不得当作权威结构树。\n1 Introduction\n∥u − uh∥A ≤ C∥r∥",
                    }
                ]
            },
            "H": {
                "mentioned_in_intro": [
                    {"reference_text": "[1] A. Author. Title.", "summary_zh": "候选相关文献。"}
                ]
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "deep.md"
            write_deep_report(
                report,
                "Theorem 2.1. Let A be SPD.\nFigure 3.1: Convergence.",
                out,
                final_target=Path(tmp) / "paper.md",
            )
            text = out.read_text(encoding="utf-8")
        self.assertIn("CLI 草稿", text)
        self.assertIn("主观点解析与理论意义", text)
        self.assertIn("局限与不足", text)
        self.assertIn("核心定理", text)
        self.assertIn("解析说明", text)
        self.assertIn("$$", text)


if __name__ == "__main__":
    unittest.main()
