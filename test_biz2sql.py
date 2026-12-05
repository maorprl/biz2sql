import sys
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from biz2sql import consult_business_to_sql

ROUND_SHARE = (
    "לכל שנת הקמה, מה אחוז החברות שביצעו לפחות סבב גיוס אחד, "
    "מתוך כלל החברות שהוקמו באותה שנה?"
)
SECTOR_AVERAGE = "אילו חברות מעסיקות יותר עובדים מהממוצע של הסקטור שלהן?"
KEEP_COMPANIES = "הצג לכל חברה כמה סבבי גיוס היו לה, כולל חברות בלי סבבים."


class PracticeTests(unittest.TestCase):
    def test_lookup_distinguishes_share_from_change(self):
        result = consult_business_to_sql("איפה בחוברות יש אחוזים?", "lookup")
        self.assertEqual(
            [(ref.workbook, ref.section, ref.print_page) for ref in result.references],
            [("ב׳", "5.1", 24), ("ה׳", "2.6", 19)],
        )
        change = consult_business_to_sql("איך מחשבים שיעור שינוי מחודש קודם?", "lookup")
        self.assertEqual(len(change.references), 1)
        self.assertEqual(change.references[0].section, "2.6")

    def test_guidance_skips_denominator_already_stated(self):
        result = consult_business_to_sql(ROUND_SHARE)
        self.assertEqual(result.case_id, "share_with_round")
        self.assertEqual(result.step, 2)
        self.assertEqual(result.hint.stage, "מקורות הנתונים")
        follow_up = consult_business_to_sql(case_id=result.case_id, step=result.next_step)
        self.assertIn("שלושה סבבים", follow_up.hint.question)
        self.assertEqual(follow_up.approaches, ())

    def test_example_stays_on_same_step_and_hints_keep_alternatives_hidden(self):
        result = consult_business_to_sql(SECTOR_AVERAGE)
        example = consult_business_to_sql(
            case_id=result.case_id, step=result.step, hint_level="example"
        )
        self.assertEqual(example.hint.question, result.hint.question)
        self.assertEqual(result.hint.example, "")
        self.assertTrue(example.hint.example)
        self.assertEqual(result.approaches, ())
        self.assertEqual(example.approaches, ())
        alternatives = consult_business_to_sql(
            intent="alternatives", case_id=result.case_id
        )
        self.assertEqual(len(alternatives.approaches), 2)
        self.assertIsNone(alternatives.hint)

    def test_scope_checks_do_not_assert_an_unstated_requirement(self):
        for query in (
            "מה ממוצע ההכנסות של חברות בכל סקטור?",
            "לכל חברה, כמה סבבים יש ללא תאריך?",
            "מה אחוז החברות שביצעו לפחות שני סבבים, לפי שנת הקמה?",
            "מצא את שער הדולר של היום",
        ):
            with self.subTest(query=query):
                result = consult_business_to_sql(query)
                self.assertEqual(result.status, "no_match")
                self.assertIsNone(result.hint)
                self.assertEqual(result.references, ())
        self.assertEqual(consult_business_to_sql().status, "needs_input")

    def test_company_count_starts_with_the_preserved_source(self):
        result = consult_business_to_sql(KEEP_COMPANIES)
        self.assertEqual(result.case_id, "count_rounds_keep_companies")
        self.assertEqual(result.hint.stage, "מקורות הנתונים")
        self.assertIn("חברה בלי סבבים", result.hint.question)


class McpTests(unittest.IsolatedAsyncioTestCase):
    async def test_local_client_discovers_tool_and_receives_structured_output(self):
        command = StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).with_name("biz2sql.py"))],
        )
        async with stdio_client(command) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                self.assertEqual(
                    [tool.name for tool in tools.tools], ["consult_business_to_sql"]
                )
                result = await session.call_tool(
                    tools.tools[0].name,
                    {"query": KEEP_COMPANIES, "intent": "guide"},
                )
                self.assertFalse(result.isError)
                self.assertEqual(result.structuredContent["status"], "matched")
                self.assertEqual(result.structuredContent["hint"]["stage"], "מקורות הנתונים")
