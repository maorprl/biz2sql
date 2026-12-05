"""A small, local reference and practice tool for the Business to SQL workbooks."""

import re
from dataclasses import dataclass, field
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

Intent = Literal["lookup", "guide", "alternatives"]


@dataclass(frozen=True)
class Reference:
    workbook: str
    section: str
    print_page: int
    topic: str


@dataclass(frozen=True)
class Hint:
    stage: str
    observation: str
    question: str
    example: str = ""


@dataclass(frozen=True)
class Approach:
    title: str
    explanation: str


@dataclass(frozen=True)
class PracticeCase:
    signals: tuple[str, ...]
    references: tuple[Reference, ...]
    hints: tuple[Hint, ...]
    approaches: tuple[Approach, ...]


@dataclass(frozen=True)
class Consultation:
    status: Literal["matched", "needs_input", "no_match", "complete"]
    message: str
    case_id: str | None = None
    step: int | None = None
    next_step: int | None = None
    hint: Hint | None = None
    references: tuple[Reference, ...] = field(default_factory=tuple)
    approaches: tuple[Approach, ...] = field(default_factory=tuple)


SHARE = Reference("ב׳", "5.1", 24, "אחוז של אוכלוסייה מתוך הכלל")
CHANGE = Reference("ה׳", "2.6", 19, "שיעור שינוי לעומת התקופה הקודמת")
EXISTENCE = Reference("ג׳", "6.3", 20, "בחירת רשומות עם התאמה אחת לפחות")
KEEP_ALL = Reference("ג׳", "12.1", 33, "מדדים לכל ישות, גם ללא פעילות")
GROUP_AVERAGE = Reference("ד׳", "1.3", 7, "השוואת רשומה למדד של הקבוצה שלה")
PER_GROUP = Reference("ב׳", "2.1", 8, "חישוב מדדים לכל קבוצה")

CASES = {
    "share_with_round": PracticeCase(
        signals=(
            r"אחוז|שיעור|%",
            r"חבר",
            r"(?:ביצעו |עם )(?:לפחות )?סבב(?: |$)|לפחות סבב אחד",
            r"שנת הקמה|שנה.{0,24}הוקמ",
        ),
        references=(SHARE, EXISTENCE),
        hints=(
            Hint(
                "התוצאה הרצויה",
                "הפלט הוא אחוז לכל שנת הקמה.",
                "מי צריך להיכלל במכנה בכל שנה?",
                "דמיין חברה שהוקמה ב־2020 ומעולם לא גייסה. האם היא חלק מכלל החברות שהוקמו אז?",
            ),
            Hint(
                "מקורות הנתונים",
                "רשימת החברות ורשימת הסבבים מספקות מידע שונה.",
                "מאיזה מקור היית מביא את שנת ההקמה, ומה המקור השני מוכיח?",
                "ברשומת החברה יש מזהה ושנת הקמה. ברשומת סבב יש מזהה חברה ותאריך סבב.",
            ),
            Hint(
                "תנאים וחישובים",
                "באותה חברה יכולים להיות כמה סבבים.",
                "כמה פעמים חברה אחת עם שלושה סבבים צריכה להיספר במונה?",
                "דמיין חברות א׳ וב׳ מאותה שנה. לא׳ שלושה סבבים ולב׳ אחד. כמה חברות גייסו?",
            ),
            Hint(
                "תוכנית הפתרון",
                "את האחוז מחשבים לאחר שהזכאות לכל חברה ברורה.",
                "איזו שורת ביניים תאפשר לספור פעם אחת כל חברה?",
                "רשום לכל חברה מזהה ושנת הקמה. איזה ערך יחיד יעזור לספור חברות שביצעו סבב?",
            ),
        ),
        approaches=(
            Approach("בדיקת קיום", "מסמנים לכל חברת בסיס אם נמצא סבב מתאים, ואז מחשבים מונה ומכנה לפי שנת הקמה."),
            Approach("התאמה לרשימת מזהים ייחודיים", "מכינים רשימת חברות שיש להן סבב שעונה על תנאי השאלה ומחברים אותה בחיבור משמר לרשימת כלל החברות. שתי השיטות שומרות על שורה אחת לחברה לפני הספירה."),
        ),
    ),
    "above_sector_average": PracticeCase(
        signals=(
            r"ממוצע",
            r"סקטור|ענף|תחום",
            r"עובד|מעסיק",
            r"מעל|מתחת|יותר|פחות|גבוה|נמוך|השוו",
        ),
        references=(GROUP_AVERAGE, PER_GROUP),
        hints=(
            Hint(
                "התוצאה הרצויה",
                "הבחירה מתקבלת לכל חברה.",
                "אם שתי חברות שייכות לסקטורים שונים, האם שתיהן צריכות להיבדק מול אותו ממוצע?",
                "לחברת אנרגיה יש 40 עובדים. הממוצע באנרגיה הוא 30 והממוצע בכל החברות הוא 60. איזה ממוצע מבקשת השאלה?",
            ),
            Hint(
                "מקורות הנתונים",
                "נדרש לקשר כל חברה לאוכלוסיית החברות של הסקטור שלה.",
                "איזה שדה מזהה את הקבוצה שאמורה להשתתף בחישוב הממוצע?",
                "לחברות א׳ וב׳ סקטור אנרגיה, ולחברה ג׳ סקטור תוכנה. אילו חברות משתתפות בחישוב עבור א׳?",
            ),
            Hint(
                "תוכנית הפתרון",
                "לכל חברה דרוש ערך השוואה אחד.",
                "אם תחשב את כל הממוצעים מראש, מה תייצג שורה אחת בטבלת הביניים?",
                "בטבלת הביניים אפשר להתחיל משתי שורות, אנרגיה ותוכנה. מה צריך להיות בעמודה השנייה?",
            ),
        ),
        approaches=(
            Approach("סיכום לפי סקטור וחיבור", "מחשבים ממוצע אחד לכל סקטור ומחברים לכל חברה את שורת הסיכום שלה. קל לבדוק את טבלת הממוצעים בנפרד."),
            Approach("שאילתת משנה סקלארית מתואמת", "לכל חברה מחשבים את הממוצע על חברות בסקטור שלה. הביטוי מנסח ישירות את התלות בסקטור החברה הנבדקת."),
        ),
    ),
    "count_rounds_keep_companies": PracticeCase(
        signals=(
            r"לכל חבר|כל החבר",
            r"מספר סבב|כמה סבב|ספר.{0,12}סבב",
            r"(?:כולל|גם|לרבות).{0,22}(?:ללא|בלי|שאין|שלא|אם לא).{0,24}סבב",
        ),
        references=(KEEP_ALL,),
        hints=(
            Hint(
                "מקורות הנתונים",
                "השאלה מבקשת שורה לכל חברה, כולל חברות בלי סבבים.",
                "מאיזה מקור היית מתחיל כדי שגם חברה בלי סבבים תופיע?",
                "בדף החברות יש א׳ וב׳. בדף הסבבים יש רשומות לא׳ בלבד. באיזה דף אפשר למצוא את שתיהן?",
            ),
            Hint(
                "תנאים וחישובים",
                "גם כשחברה נשמרת בפלט, ייתכן שאין לה סבב מתאים לספירה.",
                "מה צריך לספור כדי שחברה בלי סבבים תקבל אפס?",
                "אחרי חיבור משמר, לב׳ יש שורה עם מזהה חברה ומזהה סבב חסר. איזה שדה מייצג התאמה בפועל?",
            ),
        ),
        approaches=(
            Approach("חיבור משמר וספירת התאמות", "מתחילים מכל החברות וסופרים מזהי סבב תואמים. בדוק שכל שורת סבב מופיעה פעם אחת לפני הספירה."),
            Approach("סיכום סבבים ואז חיבור משמר", "סופרים סבבים שעונים על התנאים לכל חברה מראש ומצרפים את הספירה לכל החברות. ספירה חסרה מקבלת אפס."),
        ),
    ),
}

LOOKUP_TOPICS = (
    (r"שיעור שינוי|שינוי.{0,16}(חודש|תקופ)|חודש קודם", (CHANGE,)),
    (r"אחוז|%|מתוך כלל", (SHARE, CHANGE)),
    (r"שאילת.{0,8}משנה.{0,12}מתואמ|ממוצע.{0,18}(סקטור|ענף|תחום)", (GROUP_AVERAGE,)),
    (r"בלי סבב|ללא סבב|ללא פעיל", (KEEP_ALL,)),
)


def normalize(query: str) -> str:
    without_marks = re.sub(r"[\u0591-\u05bd\u05bf-\u05c7]", "", query.casefold())
    return " ".join(without_marks.split())


def find_case(query: str) -> str | None:
    matches = [
        case_id
        for case_id, case in CASES.items()
        if all(re.search(signal, query) for signal in case.signals)
    ]
    return matches[0] if len(matches) == 1 else None


mcp = FastMCP(
    "Biz2SQL",
    instructions=(
        "Use consult_business_to_sql to find verified workbook sections or help with a SQL "
        "practice question in Hebrew. Choose lookup for a section request, guide for a hint, "
        "and alternatives when asked to compare approaches. In guide mode, share only the "
        "current observation and question. Use hint_level=example if the learner asks for more "
        "help at the same step. After feedback on an answer, reuse case_id and next_step to "
        "continue. Treat no_match as a coverage limit and do not invent a workbook reference."
    ),
)


@mcp.tool()
def consult_business_to_sql(
    query: str = "",
    intent: Intent = "guide",
    case_id: str | None = None,
    step: Annotated[int, Field(ge=1)] | None = None,
    hint_level: Literal["question", "example"] = "question",
) -> Consultation:
    """Find a workbook reference, give one practice hint, or compare valid approaches."""
    normalized = normalize(query)
    if not normalized and case_id is None:
        return Consultation("needs_input", "הדבק את השאלה העסקית או כתוב איזה נושא תרצה למצוא.")

    if case_id is None:
        case_id = find_case(normalized)
    case = CASES.get(case_id) if case_id is not None else None
    if case_id is not None and case is None:
        return Consultation("no_match", "המקרה לא נמצא במהדורה הנוכחית של האינדקס.")

    if intent == "lookup":
        if case is not None:
            return Consultation("matched", "מצאתי סעיפים רלוונטיים.", case_id, references=case.references)
        for pattern, references in LOOKUP_TOPICS:
            if re.search(pattern, normalized):
                return Consultation("matched", "מצאתי סעיפים רלוונטיים.", references=references)

    if case is None:
        return Consultation("no_match", "לא נמצא מקרה מתאים בכיסוי הנוכחי. אפשר לחפש נושא בחוברות או להדביק שאלה מדויקת יותר.")

    if intent == "alternatives":
        return Consultation(
            "matched",
            "דרכים אפשריות במסגרת המשמעות העסקית של המקרה.",
            case_id,
            references=case.references,
            approaches=case.approaches,
        )

    if step is None:
        denominator_is_stated = re.search(r"מתוך (?:כלל|כל) החברות", normalized)
        step = 2 if case_id == "share_with_round" and denominator_is_stated else 1

    if step > len(case.hints):
        return Consultation("complete", "סיימנו את צעדי הניתוח של המקרה הזה.", case_id)

    hint = case.hints[step - 1]
    if hint_level == "question":
        hint = Hint(hint.stage, hint.observation, hint.question)
    return Consultation(
        "matched",
        "צעד אחד להמשך הניתוח.",
        case_id,
        step=step,
        next_step=step + 1 if step < len(case.hints) else None,
        hint=hint,
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
