import os
import shutil

AS_REPORT = {
    "Author_Scanner/README.md": r"""# Author Scanner - Stakeholder Report
This project requires XeLaTeX or LuaLaTeX.

## Branding Applied
- **Primary Color**: Deep Emerald Green (`#004D40`)
- **Secondary Color**: Light Mint (`#00BFA5`)
- **Accent Color**: Soft Coral (`#FF7043`)
""",
    "Author_Scanner/styles/report_style.sty": r"""\ProvidesPackage{styles/report_style}
\RequirePackage{xcolor}
\RequirePackage{geometry}
\RequirePackage{fancyhdr}
\RequirePackage{titlesec}
\RequirePackage{graphicx}
\RequirePackage[many]{tcolorbox}
\RequirePackage{booktabs}
\RequirePackage{enumitem}
\RequirePackage{hyperref}
\RequirePackage{polyglossia}

\definecolor{primaryColor}{HTML}{004D40}
\definecolor{secondaryColor}{HTML}{00BFA5}
\definecolor{accentColor}{HTML}{FF7043}

\geometry{a4paper, margin=2.5cm, top=3cm, bottom=3cm}
\setdefaultlanguage{arabic}
\setotherlanguage{english}
\newfontfamily\arabicfont[Script=Arabic, Scale=1.1]{Amiri}
\newfontfamily\arabicfontsf[Script=Arabic, Scale=1.1]{Amiri}

\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0.4pt}
\renewcommand{\headrule}{\hbox to\headwidth{\color{primaryColor}\leaders\hrule height \headrulewidth\hfill}}
\fancyhead[R]{\textcolor{primaryColor}{\textbf{Author Scanner}}}
\fancyhead[L]{\textcolor{secondaryColor}{التقرير التنفيذي}}
\fancyfoot[C]{\thepage}

\titleformat{\section}{\color{primaryColor}\Huge\bfseries}{\thesection}{1em}{}
\titleformat{\subsection}{\color{secondaryColor}\Large\bfseries}{\thesubsection}{1em}{}
\titleformat{\subsubsection}{\color{primaryColor}\large\bfseries}{\thesubsubsection}{1em}{}

\newtcolorbox{uicard}[1][]{colback=white, colframe=secondaryColor, boxrule=1pt, arc=3mm, auto outer arc, drop shadow=black!10!white, fonttitle=\bfseries\large, coltitle=white, title=#1, enlarge top by=2mm, enlarge bottom by=2mm}
\newtcolorbox{alertcard}[1][]{colback=accentColor!10, colframe=accentColor, boxrule=1pt, arc=3mm, title=#1, coltitle=black, fonttitle=\bfseries}
\setlist[itemize]{label=\textcolor{secondaryColor}{\textbullet}}
\hypersetup{colorlinks=true, linkcolor=primaryColor, filecolor=secondaryColor, urlcolor=primaryColor}
""",
    "Author_Scanner/main.tex": r"""\documentclass[12pt, a4paper]{article}
\usepackage{styles/report_style}
\begin{document}
\begin{titlepage}
    \centering
    \vspace*{4cm}
    {\Huge \textcolor{primaryColor}{\textbf{Author Scanner}}} \\[1cm]
    {\LARGE \textcolor{secondaryColor}{التقرير التنفيذي لتقييم المنتج}} \\[2cm]
    \vfill
    {\Large إعداد: مستشار المنتج وخبير تجربة المستخدم} \\[0.5cm]
    {\large \today}
\end{titlepage}
\newpage
\tableofcontents
\newpage
\include{sections/executive_summary}
\include{sections/overview}
\include{sections/evaluation}
\include{sections/recommendations}
\include{sections/conclusion}
\end{document}
""",
    "Author_Scanner/sections/executive_summary.tex": r"""\section{التقرير التنفيذي}
\begin{uicard}[نبذة عن المنتج]
يهدف نظام \textbf{Author Scanner} إلى مساعدة المؤسسات الأكاديمية والباحثين في تقييم وتحليل الملفات الشخصية للأكاديميين، من خلال تتبع مؤشرات الأداء كـ H-index، حجم الاستشهادات، وشبكات التعاون البحثي.
\end{uicard}
\subsection*{الهدف}
تقييم كفاءة المنتج في عرض البيانات الشخصية المعقدة، وتحليل واجهة المستخدم الخاصة بالرسوم البيانية، مع تقديم توصيات لتعزيز التفاعل.
\subsection*{الفئة المستهدفة}
\begin{itemize}
    \item مسؤولو التوظيف الأكاديمي.
    \item الباحثون.
    \item لجان التقييم والترقية.
\end{itemize}
\subsection*{التقييم العام}
أداة حيوية لتقييم المواهب الأكاديمية. الواجهة تتسم بالحيوية والتشجيع المستمر بفضل التنسيق اللوني الذي يعكس النمو. التحدي الأبرز يكمن في تنظيم الكثافة المعلوماتية للباحثين المخضرمين.
""",
    "Author_Scanner/sections/overview.tex": r"""\section{نظرة عامة على المنتج}
\subsection{أهم الوظائف}
\begin{itemize}
    \item \textbf{البحث الشامل:} العثور على باحثين حسب التخصص أو الجامعة.
    \item \textbf{تحليل التعاون:} تمثيل مرئي تفاعلي لشبكات المؤلفين المشاركين.
    \item \textbf{مقاييس التأثير:} استعراض دقيق لمؤشر H-index والاستشهادات.
\end{itemize}
\subsection{القيمة للمستخدم}
تمكين الباحثين من قياس تأثيرهم واكتشاف شركاء محتملين.
\subsection{القيمة للمؤسسة}
تقييم المتقدمين للوظائف الأكاديمية بدقة وقياس الجودة البحثية للكادر التعليمي.
""",
    "Author_Scanner/sections/evaluation.tex": r"""\section{التقييم}
\subsection{تجربة المستخدم (UX)}
\subsubsection*{سهولة الاستخدام}
شريط البحث المركزي واضح. عرض الملفات الشخصية منطقي ويبدأ بالمعلومات الأساسية نزولاً إلى التحليلات المعقدة.
\subsubsection*{رحلة المستخدم}
تجربة استكشاف الباحثين سلسة. الرسوم البيانية التفاعلية للتعاون ممتازة، ولكنها تتباطأ مع البيانات الضخمة.
\subsection{واجهة المستخدم (UI)}
\subsubsection*{التصميم والاتساق}
تم الاعتماد على الأخضر الزمردي مما يبعث رسالة لاشعورية تتعلق بـ "النمو". الأيقونات تبرز الإنجازات الأكاديمية بنجاح.
\subsubsection*{تنظيم العناصر}
البطاقات التعريفية مصممة بعناية وتبرز أهم 3 مؤشرات في الجزء العلوي.
\subsection{الأداء}
سريع في الاستعلامات المباشرة، مع وجود بطء طفيف عند معالجة المخططات الشبكية الكبيرة.
""",
    "Author_Scanner/sections/recommendations.tex": r"""\section{نقاط القوة، فرص التحسين، والمخاطر}
\subsection{نقاط القوة}
\begin{itemize}
    \item محرك الرسوم البيانية الشبكية مذهل بصرياً.
    \item استعراض سريع لملخص التأثير دون الحاجة للتعمق.
    \item تصميم يبعث على الإيجابية وتحفيز الإنتاجية.
\end{itemize}
\subsection{فرص التحسين}
\begin{itemize}
    \item إضافة خاصية تجميع/طي (Collapse) للقوائم الطويلة.
    \item إضافة خيار تصدير السيرة الذاتية.
    \item تحسين أداء المخططات للباحثين ذوي التعاون الكثيف.
\end{itemize}
\subsection{المخاطر}
\begin{alertcard}[خطر الأداء والتشتت البصري]
الرسوم البيانية المعقدة جداً قد تسبب إرهاقاً بصرياً وبطئاً في المتصفح.
\end{alertcard}
\subsection{التوصيات ذات الأولوية}
\subsubsection*{أولوية عالية}
\begin{itemize}
    \item إضافة زر تصدير السيرة الذاتية.
    \item تحسين خوارزمية عرض شبكات التعاون الكبيرة.
\end{itemize}
""",
    "Author_Scanner/sections/conclusion.tex": r"""\section{الخلاصة}
يُعد \textbf{Author Scanner} منتجاً قوياً يسد ثغرة حقيقية في تحليل المخرجات الفردية. تصميمه المتمركز حول الباحث ناجح، ومع تقليل الكثافة المعلوماتية، سيكون الأداة المفضلة لدى الجميع.
"""
}

ID_REPORT = {
    "Institution_Dashboard/README.md": r"""# Institution Dashboard - Stakeholder Report
This project requires XeLaTeX or LuaLaTeX.

## Branding Applied
- **Primary Color**: Slate Gray (`#263238`)
- **Secondary Color**: Indigo (`#3F51B5`)
- **Accent Color**: Magenta/Pink (`#E91E63`)
""",
    "Institution_Dashboard/styles/report_style.sty": r"""\ProvidesPackage{styles/report_style}
\RequirePackage{xcolor}
\RequirePackage{geometry}
\RequirePackage{fancyhdr}
\RequirePackage{titlesec}
\RequirePackage{graphicx}
\RequirePackage[many]{tcolorbox}
\RequirePackage{booktabs}
\RequirePackage{enumitem}
\RequirePackage{hyperref}
\RequirePackage{polyglossia}

\definecolor{primaryColor}{HTML}{263238}
\definecolor{secondaryColor}{HTML}{3F51B5}
\definecolor{accentColor}{HTML}{E91E63}

\geometry{a4paper, margin=2.5cm, top=3cm, bottom=3cm}
\setdefaultlanguage{arabic}
\setotherlanguage{english}
\newfontfamily\arabicfont[Script=Arabic, Scale=1.1]{Amiri}
\newfontfamily\arabicfontsf[Script=Arabic, Scale=1.1]{Amiri}

\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0.4pt}
\renewcommand{\headrule}{\hbox to\headwidth{\color{primaryColor}\leaders\hrule height \headrulewidth\hfill}}
\fancyhead[R]{\textcolor{primaryColor}{\textbf{Institution Dashboard}}}
\fancyhead[L]{\textcolor{secondaryColor}{التقرير التنفيذي}}
\fancyfoot[C]{\thepage}

\titleformat{\section}{\color{primaryColor}\Huge\bfseries}{\thesection}{1em}{}
\titleformat{\subsection}{\color{secondaryColor}\Large\bfseries}{\thesubsection}{1em}{}
\titleformat{\subsubsection}{\color{primaryColor}\large\bfseries}{\thesubsubsection}{1em}{}

\newtcolorbox{uicard}[1][]{colback=white, colframe=secondaryColor, boxrule=1pt, arc=3mm, auto outer arc, drop shadow=black!10!white, fonttitle=\bfseries\large, coltitle=white, title=#1, enlarge top by=2mm, enlarge bottom by=2mm}
\newtcolorbox{alertcard}[1][]{colback=accentColor!10, colframe=accentColor, boxrule=1pt, arc=3mm, title=#1, coltitle=black, fonttitle=\bfseries}
\setlist[itemize]{label=\textcolor{secondaryColor}{\textbullet}}
\hypersetup{colorlinks=true, linkcolor=primaryColor, filecolor=secondaryColor, urlcolor=primaryColor}
""",
    "Institution_Dashboard/main.tex": r"""\documentclass[12pt, a4paper]{article}
\usepackage{styles/report_style}
\begin{document}
\begin{titlepage}
    \centering
    \vspace*{4cm}
    {\Huge \textcolor{primaryColor}{\textbf{Institution Dashboard}}} \\[1cm]
    {\LARGE \textcolor{secondaryColor}{التقرير التنفيذي لتقييم المنتج}} \\[2cm]
    \vfill
    {\Large إعداد: مستشار المنتج وخبير تجربة المستخدم} \\[0.5cm]
    {\large \today}
\end{titlepage}
\newpage
\tableofcontents
\newpage
\include{sections/executive_summary}
\include{sections/overview}
\include{sections/evaluation}
\include{sections/recommendations}
\include{sections/conclusion}
\end{document}
""",
    "Institution_Dashboard/sections/executive_summary.tex": r"""\section{التقرير التنفيذي}
\begin{uicard}[نبذة عن المنتج]
منصة \textbf{Institution Dashboard} عبارة عن لوحة تحكم استراتيجية للقيادات الجامعية، تهدف لتوفير رؤية شمولية لإنتاجية المؤسسة، تصنيفها، والإنفاق المالي.
\end{uicard}
\subsection*{الهدف}
تقييم المنتج من منظور الإدارة الاستراتيجية وتحليل قدرته على تقديم رؤى واضحة من البيانات الضخمة.
\subsection*{الفئة المستهدفة}
\begin{itemize}
    \item رؤساء الجامعات ووكلاء البحث العلمي.
    \item مديرو الشؤون المالية والمنح.
    \item لجان التخطيط الاستراتيجي.
\end{itemize}
\subsection*{التقييم العام}
أداة مؤسسية رفيعة المستوى تعكس الجدية الإدارية. الطابع الرسمي للواجهة ممتاز. التحدي يكمن في تخصيص اللوحات لتقليل الفوضى البصرية أمام الإدارات المختلفة.
""",
    "Institution_Dashboard/sections/overview.tex": r"""\section{نظرة عامة على المنتج}
\subsection{أهم الوظائف}
\begin{itemize}
    \item \textbf{متابعة الإنتاج:} متابعة الإنتاج الكلي للجامعة.
    \item \textbf{مراقبة الميزانيات:} تحليل إنفاق النشر المفتوح (OA).
    \item \textbf{مؤشرات الأداء:} تتبع نسبة الأبحاث المقبولة والاستشهادات.
\end{itemize}
\subsection{القيمة للمستخدم}
توفير الوقت وتقديم الأرقام فوراً لاتخاذ قرارات دقيقة.
\subsection{القيمة للمؤسسة}
تقليل الهدر المالي وتعظيم العائد على الاستثمار البحثي.
""",
    "Institution_Dashboard/sections/evaluation.tex": r"""\section{التقييم}
\subsection{تجربة المستخدم (UX)}
\subsubsection*{سهولة الاستخدام}
استخدام المرشحات يعمل بدقة. عرض البيانات الأولية مبني بشكل جيد.
\subsubsection*{رحلة المستخدم}
تصدير التقارير المعقدة يحتاج لبعض الوقت، ويُفضل إضافته كعملية في الخلفية.
\subsection{واجهة المستخدم (UI)}
\subsubsection*{التصميم والاتساق}
تم استخدام ألوان داكنة لتعزيز طابع الـ "Enterprise". الألوان التحذيرية ممتازة لتوضيح تجاوز الميزانيات.
\subsubsection*{تنظيم العناصر}
تعتمد اللوحة على الشبكات الواسعة، وهو توزيع متوازن على الشاشات الكبيرة ولكنه يفتقر للتجاوب على الشاشات الأصغر.
\subsection{الأداء}
تتعامل اللوحة مع آلاف السجلات بثبات.
""",
    "Institution_Dashboard/sections/recommendations.tex": r"""\section{نقاط القوة، فرص التحسين، والمخاطر}
\subsection{نقاط القوة}
\begin{itemize}
    \item خيارات تنقيب في البيانات عالية الكفاءة.
    \item هوية بصرية جادة توحي بالثقة والأمان.
    \item شفافية تامة في تتبع الإنفاق الأكاديمي.
\end{itemize}
\subsection{فرص التحسين}
\begin{itemize}
    \item إتاحة إمكانية تخصيص الـ Widgets.
    \item تنفيذ عمليات استخراج التقارير الثقيلة في الخلفية.
    \item دمج تنبيهات ذكية استباقية.
\end{itemize}
\subsection{المخاطر}
\begin{alertcard}[خطر الإرباك البياني]
عرض أرقام هائلة في شاشة واحدة دون تسلسل هرمي قد يؤدي لفقدان التركيز على المؤشرات الأهم.
\end{alertcard}
\subsection{التوصيات ذات الأولوية}
\subsubsection*{أولوية عالية}
\begin{itemize}
    \item تنفيذ ميزة اللوحات القابلة للتخصيص.
    \item تطوير نظام تنبيهات ذكية للميزانيات.
\end{itemize}
""",
    "Institution_Dashboard/sections/conclusion.tex": r"""\section{الخلاصة}
تُعد \textbf{Institution Dashboard} معياراً ذهبياً في إدارة البحث العلمي المؤسسي. مع التخصيص المرن للواجهة وجعل التصدير غير متزامن، ستصبح المنصة الأداة المحورية للإدارات العليا.
"""
}

def generate(report_dict):
    for path, content in report_dict.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")

generate(AS_REPORT)
generate(ID_REPORT)

for d in [
    "Author_Scanner/assets/screenshots", 
    "Author_Scanner/assets/icons", 
    "Institution_Dashboard/assets/screenshots", 
    "Institution_Dashboard/assets/icons"
]:
    os.makedirs(d, exist_ok=True)

for p in ["Author_Scanner/assets/logo.txt", "Institution_Dashboard/assets/logo.txt"]:
    with open(p, "w", encoding="utf-8") as f:
        f.write("Placeholder for logo\n")

print("All files generated successfully.")
