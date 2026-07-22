import os

content_map = {
    "Institution_Dashboard": {
        "executive_summary.tex": r"""\section{التقرير التنفيذي}

\begin{uicard}[نبذة عن المنتج]
يهدف منتج "لوحة تحكم المؤسسات" إلى توفير واجهة مركزية ترصد النبض البحثي للمؤسسة بدقة متناهية. تعتمد اللوحة على مزامنة حية ومباشرة للبيانات الأكاديمية (\textenglish{Syncing Institutional Data}) لعرض إجمالي الأبحاث، والاستشهادات، ومؤشر الإتش، والأبحاث المدعومة للجامعة، استناداً إلى محرك سحب بيانات موثوق.
\end{uicard}

\subsection{الهدف والفئة المستهدفة}
\textbf{الهدف:} عرض مؤشرات الإنجاز المؤسسي اللحظية بشكل مرئي ومبني على مصادر موثوقة.
\textbf{الفئة المستهدفة:} الإدارة العليا للجامعة وصناع القرار في عمادة البحث العلمي.
""",
        "overview.tex": r"""\section{نظرة عامة على المنتج}

\subsection{المؤشرات المعروضة في لوحة التحكم}
\begin{itemize}
    \item \textbf{مؤشرات الأداء الرئيسية:} إجمالي الأبحاث (\textenglish{Total Papers}) مع نسبة النمو، والاستشهادات المؤثرة (\textenglish{Impact Citations})، ومؤشر الإتش (\textenglish{H-Index}) للفئة الأولى، والأبحاث الممولة برعاية الجامعة (\textenglish{Funding Papers - ZU Sponsored}).
    \item \textbf{نبض البحث (\textenglish{Research Pulse}):} مخطط بياني يقارن بين وتيرة الإنتاجية وسرعة نمو الاستشهادات زمنياً.
    \item \textbf{المحفظة الأساسية (\textenglish{Core Portfolio}):} مصفوفة تعكس هيمنة التخصصات البحثية كنسبة مئوية (مثل سيطرة تخصصات \textenglish{STEM}).
\end{itemize}

\subsection{دقة البيانات وآلية الاستخراج}
تستمد لوحة التحكم دقتها المطلقة من الاتصال المباشر مع واجهة برمجة \textenglish{Scopus API} عبر المعرف المؤسسي (\textenglish{AF-ID}). تتم مزامنة الإحصائيات عبر نصوص برمجية مخصصة تقرأ آلاف السجلات، وتقوم بحساب مؤشر الإتش فعلياً بترتيب الأبحاث تنازلياً، وتستخرج مجالات التخصص الدقيقة، مدعومة بنظام تناوب لمفاتيح \textenglish{API} لمنع الحظر وضمان وصول آمن ومستمر.
""",
        "evaluation.tex": r"""\section{التقييم التقني والوظيفي}

\subsection{الموثوقية والشفافية}
يوفر النظام خاصية المزامنة القسرية (\textenglish{Force Sync}) للوصول لبيانات اللحظة الحالية. تخزن البيانات مرحلياً في قاعدة \textenglish{SQLite} لتسريع الاستجابة على واجهة الويب، بينما يستمر المحرك الخلفي في معالجة العمليات الثقيلة (مثل تجميع آلاف الاستشهادات) بدقة تامة، مما يعزل المستخدم عن التعقيد التقني.

\subsection{تخصيص البيانات المتقدم}
يتميز النظام بقدرته على فلترة البيانات الأكاديمية لاستخراج "الأبحاث الممولة" عبر البحث الدقيق في حقول مصادر التمويل في \textenglish{Scopus}، مما يعطي دليلاً ملموساً على العائد من الاستثمار للجامعة.
""",
        "recommendations.tex": r"""\section{نقاط القوة وفرص التحسين التقني}

\subsection{نقاط القوة المبرمجة}
\begin{itemize}
    \item واجهة بصرية شديدة النقاء تعزل القيادات الأكاديمية عن تعقيدات قواعد البيانات.
    \item حساب ديناميكي وفعلي لمؤشر الإتش، وليس الاعتماد على قيم مخزنة قديمة.
    \item كفاءة معمارية في فصل المهام؛ حيث تعالج الأرقام السريعة فورياً وتؤجل الإحصاءات الضخمة للمحرك الخلفي.
\end{itemize}

\subsection{فرص التحسين المستقبلي}
\begin{itemize}
    \item توسيع مصفوفة "المحفظة الأساسية" لتشمل خريطة جغرافية للتعاون الدولي.
    \item إضافة تصدير تقارير آلية مقتطعة بصيغة \textenglish{PDF} مباشرة من الشاشة الحالية للمشاركة السريعة.
\end{itemize}
""",
        "conclusion.tex": r"""\section{الخلاصة}

\subsection{التقييم العام}
تُعد لوحة تحكم المؤسسات نافذة شفافة ودقيقة لقراءة مسار الجامعة الأكاديمي. بفضل تصميمها الموجه للبيانات (\textenglish{Data-Driven}) والمربوط تقنياً بالمصادر الأولية مباشرة، تقدم الأداة ضمانة أكيدة بصحة الأرقام المعروضة (كالأبحاث، والتأثير، والتمويل) وسرعة الوصول إليها، مما يشكل داعماً رئيسياً للقرارات الاستراتيجية.
"""
    }
}

base_path = r"c:\Users\hamza\PycharmProjects\PythonProject4"
project = "Institution_Dashboard"
sections = content_map[project]
project_path = os.path.join(base_path, project, "sections")

for file_name, content in sections.items():
    file_path = os.path.join(project_path, file_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {file_path}")

print("Institution Dashboard rewritten based on new criteria.")
