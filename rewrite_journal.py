import os

content_map = {
    "Journal_Scanner": {
        "executive_summary.tex": r"""\section{التقرير التنفيذي}

\begin{uicard}[نبذة عن المنتج]
يهدف نظام "فحص مخاطر المجلات" (\textenglish{Journal Risk Scanner}) إلى توفير تدقيق عميق وشامل لتاريخ النشر الخاص بأي مجلة علمية من خلال إدخال الرقم التسلسلي المعياري (\textenglish{ISSN}). يعتمد النظام على محرك ذكاء اصطناعي ونماذج تعلم آلي لتوليد مؤشر الصحة العصبية (\textenglish{Neural Health Index}) وتحديد التوصيات الأمنية، مما يسهم في حماية الباحثين والمؤسسات من المجلات المفترسة.
\end{uicard}

\subsection{الهدف والفئة المستهدفة}
\textbf{الهدف:} التدقيق العميق والأوتوماتيكي للمجلات باستخدام خوارزميات رياضية لكشف التلاعب الأكاديمي.
\textbf{الفئة المستهدفة:} الباحثون الأكاديميون ولجان أخلاقيات البحث العلمي.
""",
        "overview.tex": r"""\section{نظرة عامة على المنتج}

\subsection{المؤشرات المعروضة في النظام}
\begin{itemize}
    \item \textbf{التدقيق العميق للمجلات:} إمكانية إدخال معرف \textenglish{ISSN} منفرد لإجراء فحص تاريخي فوري وشامل (\textenglish{AI-driven audit}).
    \item \textbf{مؤشر الصحة العصبية (\textenglish{Neural Health Index}):} درجة مئوية تعكس مدى موثوقية واستقرار المجلة مع توضيح نسبة الثقة في البيانات المجمعة (\textenglish{Data Confidence}).
    \item \textbf{رؤى التدقيق (\textenglish{Audit Insights}):} رسوم بيانية تفاعلية تستعرض المسار الزمني للمقالات (\textenglish{Articles}) والاستشهادات (\textenglish{Citations}) منذ سنوات التأسيس.
    \item \textbf{توصيات الذكاء الاصطناعي (\textenglish{AI Recommendation}):} نتيجة نهائية واضحة (مثل: \textenglish{SAFE}) مصحوبة بتفسير لغوي لنمط النشر.
\end{itemize}

\subsection{القيمة العلمية}
توفر الواجهة تقييماً رياضياً حاسماً ونهائياً بنظرة واحدة، دون الحاجة لتحليل جداول البيانات المعقدة يدوياً.
""",
        "evaluation.tex": r"""\section{آلية العمل والمقاييس الرياضية}

\subsection{دقة البيانات (\textenglish{Accuracy})}
تعتمد دقة النظام (والتي قد تبلغ 100\% في مقياس الثقة) على جلب بيانات حقيقية مباشرة. يتم استخراج الاستشهادات والمقالات تاريخياً سنة بسنة، وتمرر هذه السلاسل الزمنية عبر فلاتر لتنظيف البيانات، ثم تُغذى لنماذج التعلم الآلي المحملة محلياً لضمان موثوقية الاستجابة القصوى.

\subsection{النماذج والمقاييس الرياضية (\textenglish{Math \& ML Metrics})}
يعمل محرك التعلم الآلي (\textenglish{ML}) على حساب مؤشرات معقدة، مثل الميل المعياري للنمو (\textenglish{Normalized Slope}) ونسبة الانحدار (\textenglish{Decline Ratio}). كما تستخدم خوارزميات التعرف على الأنماط الزمنية لكشف سيناريوهات "الانفجار المفاجئ" (\textenglish{Volume Explosion}) أو "انهيار الاستشهادات" (\textenglish{Citation Collapse})، مما يمنح مؤشر الصحة العصبية صلابة رياضية مطلقة لا يمكن التحايل عليها.
""",
        "recommendations.tex": r"""\section{نقاط القوة وفرص التحسين التقني}

\subsection{نقاط القوة التكنولوجية}
\begin{itemize}
    \item استخدام نماذج تعلم آلي مدربة لاكتشاف أنماط الاحتيال المعقدة التي يعجز البشر عن ملاحظتها.
    \item تحويل سلاسل البيانات الزمنية التاريخية المجردة إلى مؤشر صحة عصبي واحد يسهل اتخاذ القرار بناءً عليه.
    \item توفير تفسير مبسط من الذكاء الاصطناعي يبرر سبب حصول المجلة على هذا التقييم.
\end{itemize}

\subsection{فرص التحسين المستقبلي}
\begin{itemize}
    \item دمج ميزة تتيح للمستخدمين الخبراء إضافة التغذية الراجعة لإعادة تدريب النموذج وتحديث الأوزان الرياضية.
    \item إتاحة إمكانية تصدير تقرير \textenglish{Audit Insights} كملف \textenglish{PDF} لإرفاقه مع طلبات النشر في الجامعة.
\end{itemize}
""",
        "conclusion.tex": r"""\section{الخلاصة}

\subsection{التقييم العام}
يُعد نظام \textenglish{Journal Risk Scanner} حارساً أمنياً أكاديمياً فائق الذكاء. من خلال الجمع بين البيانات التاريخية الدقيقة المستخرجة حياً، والمقاييس الرياضية المعقدة لتشخيص الأنماط، ومؤشرات التعلم الآلي المتقدمة، ينجح النظام في تبسيط أعقد التحليلات الإحصائية لتقديم نتيجة نهائية حاسمة تحمي السمعة الأكاديمية للمؤسسة.
"""
    }
}

base_path = r"c:\Users\hamza\PycharmProjects\PythonProject4"
project = "Journal_Scanner"
sections = content_map[project]
project_path = os.path.join(base_path, project, "sections")

for file_name, content in sections.items():
    file_path = os.path.join(project_path, file_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {file_path}")

print("Journal Scanner rewritten based on screenshots and ML metrics.")
