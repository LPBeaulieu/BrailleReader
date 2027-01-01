# TintypeText
This typewriter OCR application can convert JPEG typewritten text images into RTF documents, while removing typos for you!

![Image RTF basic mode](https://github.com/LPBeaulieu/Typewriter-OCR-TintypeText/blob/main/TintypeText%20basic%20rtf%20mode%20screenshot.jpg)
<h3 align="center">Tintype¶Text</h3>
<div align="center">
  
  [![License: AGPL-3.0](https://img.shields.io/badge/License-AGPLv3.0-brightgreen.svg)](https://github.com/LPBeaulieu/TintypeText/blob/main/LICENSE)
  [![GitHub last commit](https://img.shields.io/github/last-commit/LPBeaulieu/TintypeText)](https://github.com/LPBeaulieu/TintypeText)
  [![GitHub issues](https://img.shields.io/github/issues/LPBeaulieu/TintypeText)](https://github.com/LPBeaulieu/TintypeText)
  
</div>

---

<p align="left"> BrailleReader is a tool allowing you to perform Optical Character Recognition (OCR) of scanned Braille 
text written with a pen or pencil on special pages in JPEG format. A neat feature of this app is that 
you include Rich Text Formatting (RTF) commands to include formatting information such as italics, bold, 
underline, caps and smallcaps. You may also include RTF commands for line, paragraph, page and section 
breaks. This turns a sheet of paper in your very own analog word processor (thanks to RTF)! 
</p>

## 📝 Table of Contents
- [Getting Started](#getting_started)
- [Usage](#usage)
- [Author](#author)
- [Acknowledgments](#acknowledgments)


## 🏁 Getting Started <a name = "getting_started"></a>

The following instructions will be provided in great detail, as they are intended for a broad audience and will
allow to run a copy of <b>Tintype¶Text</b> on a local computer. Here is a link to an instructional video explaining the steps 1 through 8 described below: https://www.youtube.com/watch?v=FG9WUW6q3dI&list=PL8fAaOg_mhoEZkbQuRgs8MN-QSygAjdil&index=2.

The paths included in the code are formatted for Unix (Linux) operating systems (OS), so the following instructions 
are for Linux OS environments.

<b>Step 1</b>- Go to the command line in your working folder and install the <b>Atom</b> text editor to make editing the code easier:
```
sudo snap install atom --classic
```

<b>Step 2</b>- Create a virtual environment (called <i>env</i>) in your working folder:
```
python3 -m venv env
```

<b>Step 3</b>- Activate the <i>env</i> virtual environment <b>(you will need to do this step every time you use the Python code files)</b> 
in your working folder:
```
source env/bin/activate
```

<b>Step 4</b>- Install <b>PyTorch</b> (Required Fastai library to convert images into a format usable for deep learning) using the following command (or the equivalent command found at https://pytorch.org/get-started/locally/ suitable to your system):
```
pip3 install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cpu
```

<b>Step 5</b>- Install the <i>CPU-only</i> version of <b>Fastai</b> (Deep Learning Python library, the CPU-only version suffices for this application, as the character images are very small in size):
```
pip install fastai
```

<b>Step 6</b>- Install <b>OpenCV</b> (Python library for image segmentation):
```
pip install opencv-python
```

<b>Step 7</b>- Install <b>alive-Progress</b> (Python module for a progress bar displayed in command line):
```
pip install alive-progress
```

<b>Step 8</b>- Create the folder "OCR Raw Data" in your working folder:
```
mkdir "OCR Raw Data" 
```
<b>Step 9</b>- You're now ready to use <b>Tintype¶Text</b>! 🎉

## 🎈 Usage <a name="usage"></a>
For best results, the Braille text should be written with nice dark dots (for example with a 0.7 mm HB
mechanical pencil leads) and scanned at a minimal resolution of 200 dpi (in grayscale mode to save space, 
as the scans are only processed in grayscale mode). 

The Braille characters making up a word may span multiple lines, with the first characters of the next 
line being automatically stitched to those of the previous line by the code. **It will then be very  important 
to include a space as the first character of a line of the notebook pages if your previous word ended on 
the last cell of the previous line**. Also, should a word end on the very last cell of a page, you would 
need to include an empty cell as the first cell of the next page, so that there might be a space between
these two words in the final text.

The code also automatically converts any sequences of two or more spaces to a single space in the 
final text (e.g., 'An   example' would lead to 'An example').

BrailleReader detects Braille dots drawn in any of the six square subcells of every Braille cell on 
the blank notebook pages, which may be generated from the option (2) of the Main Menu. To do that,
you must first scan an empty notebook page (it doesn't matter if it is an odd or even page, as long 
as it was printed using the same settings as the remaining pages of your notebook, so that we are 
comparing apples to apples). The code will then determine the average grayscale value (a value between 
0 (black) and 255 (white)) of all the subcells found on the page. It helps to keep the fairly light 
default line color of the Braille cells, such that your Braille dots stand out nicely against them.
This way, when you draw a dot in a subcell, it will bring the average grayscale value of that subcell 
to a much lower (darker) value, and will be more likely to be detected as a dot by the code.

You may tune the grayscale threshold below which a subcell is deemed to contain a Braille dot by 
changing the value of the 'Braille Dot Detection Multiplier' in the option (2) of the Scans Processing
Settings Menu (option (3) of the Main Menu). This multiplier represents how many standard deviations 
of the distribution of blank subcell grayscale values will be subtracted from the average grayscale 
value. A larger positive value of the multiplier will select for darker subcells in order for them 
to be selected as Braille dots. However, selecting too large a value will result in some Braille 
dots to fail to be detected, as they are too light to meet the cutoff threshold. You may need to 
play a little bit with that depending on the darkness of your lines and Braille dots. Again, it 
helps to have nice dark Braille dots and fairly faint lines, such that the dots stand out more.

You will need to place the blank notebook page scan in the 'Blank Braille Cell Grid Scan' subfolder 
of the 'Scans' folder, and place your Braille scans within the 'Scans' folder before performing OCR.

Also, you may include a True Type Font ('.ttf') file in the 'Page Numbers Font TTF file' subfolder
of the root folder in order to use a different font for the page numbers than the default font.

When the code runs, it will perform segmentation (it determines the location of the Braille cells based 
on the location of the black squares at the top corners of the notebook pages. The code will create 
JPEG images within the 'JPEG images with rectangles' subfolder in the 'Scans' folder to allow
you to visualize the segmentation results. The green rectangles show the location of the detected
Braille cells, while the red squares are drawn where the code has located the black squares. The
blue rectangles show where the code was looking for the black squares, so it **is very important that 
you do not write anything within the blue rectangle area, as it could interfere with segmentation**.

While the code automatically corrects slight page tilts, you may need to rescan your page if the 
tilt was too significant for the code to handle it. The code automatically crops the outer edges of 
the page when rotating the pages so that it doesn't interfere with the detection of the black squares. 
The area that was cropped out is shown on the segmentation results images as a light gray shaded area. 
Should this area result in loss of meaningful information for you, you might prefer to scale down the 
notebook pages when printing (no smaller than 95% of the initial scale though, as the black squares 
would then be located partially below the blue rectangles mentioned above) in order to increase the 
size of the margins in the scaled down page.

<h3>BRAILLE JSON FILES</h3>
Three Braille JSON files are automatically generated by the code should they be absent 
from the root folder of the application. These contain certain sequences of Braille 
characters used to identify RTF formatting commands and Braille typeform indicators, 
with the latter being only for Unified English Braille (UEB).

Here are the basic characters of the default Grade I Braille Mode:
[['⠁', 'a'], ['⠃', 'b'], ['⠉', 'c'], ['⠙', 'd'], ['⠑', 'e'], ['⠋', 'f'], ['⠛', 'g'], 
['⠓', 'h'], ['⠊', 'i'], ['⠚', 'j'], ['⠅', 'k'], ['⠇', 'l'], ['⠍', 'm'], ['⠝', 'n'], 
['⠕', 'o'], ['⠏', 'p'], ['⠟', 'q'], ['⠗', 'r'], ['⠎', 's'], ['⠞', 't'], ['⠥', 'u'], 
['⠧', 'v'], ['⠺', 'w'], ['⠭', 'x'], ['⠽', 'y'], ['⠵', 'z'], ['⠂', ','], ['⠲', '.'], 
['⠦', '?'], ['⠖', '!'], ['⠄', '’'], ['⠤', '-'], ['⠒', ':'], ['⠆', ';'], ['⠶', "'"], 
['⠶⠶', '"'], ['⠐⠠⠤', '—'], ['⠲⠲⠲', '…'], ['⠨⠣', '['], ['⠨⠜', ']'], ['⠈⠨⠣', '['], 
['⠈⠨⠜', ']'], ['⠠⠨⠣', '['], ['⠠⠨⠜', ']'], ['⠠⠐⠣', '('], ['⠠⠐⠜', ')'], ['⠐⠣', '('], 
['⠐⠜', ')'], ['⠸⠣', '{'], ['⠸⠜', '}'], ['⠠⠸⠣', '{'], ['⠠⠸⠜', '}'], ['⠈⠠⠹', '†'], 
['⠈⠠⠻', '‡'], ['⠐⠖', '+'], ['⠐⠤', '-'], ['⠐⠦', '✕'], ['⠐⠲', '⋅'], ['⠐⠌', '÷'], 
['⠈⠜', '>'], ['⠈⠣', '<'], ['⠐⠶', '='], ['⠈⠉', '¢'], ['⠈⠎', '$'], ['⠈⠑', '€'], 
['⠈⠇', '£'], ['⠨⠴', '%'], ['⠘⠚', '°'], ['⠸⠹', '#'], ['⠈⠯', '&'], ['⠘⠉', '©'], 
['⠘⠞', '™'], ['⠸⠲', '•'], ['⠈⠁', '@'], ['⠐⠔', '*'], ['⠠⠤', '—'], ['⠸⠌', '/'], 
['⠸⠡', r'\\'], ['⠠⠦', '‘'], ['⠠⠴', '’'], ['⠈⠔', '∼'], ['⠐⠂', '〃'], ['⠘⠦', '“'], 
['⠘⠴', '”'], ['⠘⠏', '¶'], ['⠘⠗', '®'], ['⠘⠎', '§'], ['⠨⠤', '_'], ['⠸⠦', '«'], 
['⠸⠴', '»'], ['⠈⠽', '¥'], ['⠘⠰⠖', '¡'], ['⠘⠰⠦', '¿'], ['⠨⠍', 'μ'], ['⠸⠖', '±']] 

The 'Current Braille Mode' setting of the option (7) of the Scan Processing Settings Menu, 
with possible values of 1 for Grade I Braille Mode, 2 for Extended Grade I Braille Mode or 
3 for Coding Braille Mode, will determine which correspondingly named Braille JSON file is 
used to transcribe the Braille into printed form.
The first ('Grade I Braille Mode') and second ('Extended Grade I Braille Mode') modes are for
writing normal text, with the latter including grade II characters that must all exclusively
be used as groupsigns, except for ['⠯', 'and'], ['⠿', 'for'], ['⠷', 'of'], ['⠮', 'the'],
['⠾', 'with'], which may be used both as groupsigns and wordsigns. The third mode ('Coding
Braille Mode') is for generating code files. You are free to modify these JSON files should
you be using another Braille version than Unified English Braille (UEB), and the code will let
you know should there be any ambiguities in your modified JSON files that need to be
addressed.

Here is a description of the Braille JSON file keys with their default values being parenthesized.
You may modify the JSON files, however the code relies on the JSON dictionary key labels 
(e.g., 'Line Break RTF Command in Braille') to extract the Braille string values corresponding 
to these keys. You must then only modify the values (e.g., "⠸⠡⠇⠔⠑['⠀']?" for the 
'Line Break RTF Command in Braille' JSON key mentioned above), while making sure that 
any new values are not found within other values of the JSON dictionary, with the exception 
of opening and closing character formatting RTF commands (more on that below). The reason 
for this is that the code changes the Braille RTF commands sequentially and you do not want 
one of these substitutions to happen in the middle of a different RTF command. For example, 
'⠸⠡⠃' ('\b') could also be found within a hypothetical RTF command '⠸⠡⠃⠕⠇⠙' ('\bold') 
that you would have included in the Braille JSON file for illustration purposes only, 
which would lead to '\b⠕⠇⠙' if the former were processed before the latter.

<h3>AUTOMATIC TYPO REMOVAL</h3>
'Typos Braille Designator' ('⠿⠿'): The sequence of Braille characters that will automatically be removed by the code. 
Should you write Braille in ink, you could simply fill the typo with dots and include another full cell after it.

<h3>NUMERIC CHARACTERS</h3>
Any consecutive sequence of Braille characters between a-j and decimal points ('.' in English), 
thousandths separators (',' in English) or numeric fraction lines ('/'), of which sequence is 
preceded by a numeric mode indicator Braille character ('⠼') will be transcribed in numeric format.
For example, '⠼⠁⠃⠉⠂⠙⠑⠋⠲⠛⠓' would be transcribed to '123,456.78', and '⠼⠁⠌⠃' would be transcribed to '1/2'.

'Numeric Fraction Line' ('⠌', '/')
'Decimal Point Character' ('⠲', '.')
'Thousandths Separator Character' ('⠂', ',')

<h3>UPPERCASE CHARACTERS (ALL LANGUAGES), UPPERCASE WORDS AND PASSAGES (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))</h3>
'Uppercase Prefix' ('⠠'): The uppercase prefix that may be used before a Braille letter in order to capitalize it, 
or before a word ('⠠⠠') to capitalize the entire word (or up to the capitalization terminator symbol ('⠠⠄'), 
or before a passage ('⠠⠠⠠') to capitalize every letter up to the capitalization terminator symbol.
The uppercase typeform indicators are mapped to the character style number 5 
in the RTF prolog ('{\*\cs5\additive\f0\caps \sbasedon3 Caps Character Style;}' by default).

Should you be using a Braille version other than Unified English Braille (UEB), you could possibly need 
to change the value of the key 'Uppercase Prefix' in the Braille JSON dictionaries.

<h3>RTF CHARACTER FORMATTING COMMANDS IN BRAILLE (ALL LANGUAGES)</h3>
The italics, bold, underline, caps and small caps opening and closing RTF commands 
give you another option to format your text. These work in any language, provided 
that you set the corresponding JSON dictionary values to unambiguous search queries,
and that the closing RTF commands end with the numeral zero ('⠼⠚') before any optional 
spaces (['⠀']?).

Italics Opening RTF Command: '\i', default Braille value of r"⠸⠡⠊['⠀']?", 
where ['⠀']? means the presence of zero or one empty Braille cell 
(**it should be noted that the '⠀' character is an empty Braille cell and not a space!**) 
Italics Closing RTF Command: '\i0', default Braille value of r"⠸⠡⠊⠼⠚['⠀']?"

Bold Opening RTF Command: '\b', default Braille value of r"⠸⠡⠃['⠀']?"
Bold Closing RTF Command: '\b0', default Braille value of r"⠸⠡⠃⠼⠚['⠀']?"

Underline Opening RTF Command: '\ul', default Braille value of r"⠸⠡⠥⠇['⠀']?"
Underline Closing RTF Command: '\ul0', default Braille value of r"⠸⠡⠥⠇⠼⠚['⠀']?"

Caps Opening RTF Command: '\caps', default Braille value of r"⠸⠡⠉⠁⠏⠎['⠀']?"
Caps Closing RTF Command: '\caps0', default Braille value of r"⠸⠡⠉⠁⠏⠎⠼⠚['⠀']?"

Small caps Opening RTF Command: '\scaps', default Braille value of r"⠸⠡⠎⠉⠁⠏⠎['⠀']?"
Small caps Closing RTF Command: '\scaps0', default Braille value of r"⠸⠡⠎⠉⠁⠏⠎⠼⠚['⠀']?"  

<h3>A NOTE ON OPTIONAL SPACES FOLLOWING RTF COMMANDS</h3>
RTF commands such as '\b ' include an optional space after them, which does not show up 
in the rendered RTF document when opened in a word processor. Therefore, should you want 
to include a space in your text after an RTF command, it will be important to include **two**
spaces after it. For example, the string that was transcribed from Braille: 'Some\b  Bold\b0 text'
would give the following result when rendered, where bold text is flanked by two asterisks 
in this text file: 'Some **Bold**text'. Notice the missing space between '**Bold**' and 'text' 
because only one space was included in the original text.

Of note, any text following a backslash '\' in the transcribed text that is not recognized as 
a valid RTF command will typically not be displayed in a word processor, although it will still 
be visible when opening the RTF file in a simple text editor like Notepad.

Also, there are no optional spaces after RTF escapes. If you were to manually escape a special character,
any spaces included after the RTF escapes would make their way into the final document (e.g., "\'a9 2027" 
would be displayed as '© 2027' in your word processor).

<h3>TYPEFORM INDICATORS FOR ITALICS, BOLD, UNDERLINE AND SCRIPT (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))</h3>
The following typeform indicators are only valid for English Braille. Should you write with
another Braille version than Unified English Braille (UEB), you would either need to alter 
the JSON file and include your own typeform indicators, or use the opening and 
closing character formatting RTF commands described below.

The Braille typeform indicators for italicized symbols, words and passages are the following:
Symbol (the next character will be written in italics): '⠨⠆'
Word (the entire word, up to the next space or the italics terminator ('⠨⠄') will be in italics): '⠨⠂'
Passage (the entire passage, up to the next italics terminator will be in italics): '⠨⠶'
The italics typeform indicators are mapped to the character style number 4
in the RTF prolog ('{\*\cs4\additive\f0\i \sbasedon3 Italics Character Style;}' by default).

The same logic holds for the following Braille typeform indicators:

The bold typeform indicators are mapped to the character style number 6
in the RTF prolog ('{\*\cs6\additive\f0\b \sbasedon3 Bold Character Style;}' by default).

Bold Symbol: '⠘⠆'
Bold Word: '⠘⠂'
Bold Passage: '⠘⠶'
Bold Terminator (for Bold Words and Passages): '⠘⠄'

The underline typeform indicators are mapped to the character style number 7
in the RTF prolog ('{\*\cs7\additive\f0\ul \sbasedon3 Underline Character Style;}' by default).

Underline Symbol: '⠸⠆'
Underline Word: '⠸⠂'
Underline Passage: '⠸⠶'
Underline Terminator (for Underline Words and Passages): '⠸⠄'

The script typeform indicators are mapped to the character style number 8 
in the RTF prolog ('{\*\cs8\additive\f0\fs36\b Heading Character Style;}' by default).

Script Symbol: '⠈⠆'
Script Word: '⠈⠂'
Script Passage: '⠈⠶'
Script Terminator (for Script Words and Passages): '⠈⠄'

It should be noted that the superscript and subscript UEB typeform indicators are not 
supported by the code. You will need to use the Braille RTF commands for these character 
formatting elements (see the 'Other RTF Commands in Braille (All Languages)' section below).

<h3>OTHER RTF COMMANDS IN BRAILLE (ALL LANGUAGES)</h3>
Here is a list of other RTF commands with their default Braille values being parenthesized:

- 'Line Break RTF Command in Braille' ("⠸⠡⠇⠔⠑['⠀']?"): Insert a line break.

- 'Paragraph Break RTF Command in Braille' ("⠸⠡⠏⠜['⠀']?"): Insert a paragraph break. 
The code will automatically replace these with '\par\pard ' to reset the paragraph settings to their default values.

- 'Page Break RTF Command in Braille' ("⠸⠡⠏⠁⠛⠑['⠀']?"): Insert a page break.

- 'Section Break RTF Command in Braille' ("⠸⠡⠎⠃⠅⠏⠁⠛⠑['⠀']?"): Insert a section break that also starts a new page.

- 'Subscript RTF Command in Braille' ("⠸⠡⠎⠥⠃['⠀']?"): Subscript (e.g., 'You need to drink plenty of H{\sub 2}O'), 
where the curly brackets delimit the subscript command.

- 'Superscript RTF Command in Braille' ("⠸⠡⠎⠥⠏⠻['⠀']?"): Superscript (e.g., 'This is the 1{\super st} time that I use RTF commands!').

- 'Tab RTF Command in Braille' ("⠸⠡⠞⠁⠃['⠀']?"): Insert a tab.

- 'Left Alignment RTF Command in Braille' ("⠸⠡⠟⠇['⠀']?"): Left alignment for this paragraph. 
Simply add the Braille form of '\ql ' after '\par' (e.g., '\par\ql Your Left-Aligned Paragraph').

- 'Right Alignment RTF Command in Braille' ("⠸⠡⠟⠗['⠀']?"): Right alignment for this paragraph. 
Simply add the Braille form of '\qr ' after '\par' (e.g., '\par\qr Your Right-Aligned Paragraph').

- 'Centered Alignment RTF Command in Braille' ("⠸⠡⠟⠉['⠀']?"): Center alignment for this paragraph. 
Simply add the Braille form of '\qc ' after '\par' (e.g., '\par\qc Your Center Aligned Paragraph').

- 'Justified Alignment RTF Command in Braille' ("⠸⠡⠟⠚['⠀']?"): Justified alignment for this paragraph. 
Simply add the Braille form of '\qj ' after '\par' (e.g., '\par\qj Your Justified Paragraph').

- 'Do Not Split This Paragraph RTF Command in Braille' ("⠸⠡⠅⠑⠑⠏⠝['⠀']?"): Do not split this paragraph 
from the next one on different pages, if possible. This is particularly useful for heading paragraphs, 
so that they would appear on the same page as the following paragraph. For example: 
'\par\qc\keepn Heading\par Next paragraph on the same page as the heading'.

  <br><b>And that's it!</b> You're now ready to convert your typewritten manuscript into digital format! You can now type away at the cottage or in the park without worrying about your laptop's battery life 
  and still get your document polished up in digital form in the end! 🎉📖

  <h3>PROLOG FILE</h3>
BrailleReader automatically applies character styles to any Braille character formatting RTF commands or 
typeform indicators used to format the text in italics, bold, underline, caps and smallcaps. To do this, 
it extracts the character style information from the 'rtf_prolog.txt' file that is procedurally generated 
by the code should it be absent from the root folder. 

Here are the different parts making up the RTF prolog text 
(Please refer to the following excellent reference on RTF, 'RTF Pocket Guide',
by Sean M. Burke, published by O'Reilly in 2003 for more details):
1- '{\rtf1' (required) : indicates that the RTF document is in the version 1, 
which is the only ever released version.
2- '\ansi' (required) : describes the character set for the RTF file.
3- '\deff0' (required) : sets the default font as the font number zero in the font table (f0).
4- '\fonttbl' (required) : lists all of the fonts used in the document. 
Each separate font entry must end with a semicolon before the closing curly bracket.
5- '\stylesheet' (required) : lists all of the character ('\csN') and paragraph ('\sN') styles,
with 'N' representing the style number.

When modifying the character styles ('\csN', where N is the index of the character style) 
of the RTF prolog text file 'rtf_prolog.txt', it is important to keep them numbered as such:
\cs4: Italics Character Style
\cs5: Caps Character Style
\cs6: Bold Character Style
\cs7: Underline Character Style
\cs8: Script Braille Formatting Indicator Character Style
\cs9: Smallcaps Character Style

Also, you must avoid including spaces between any formatting commands and you need to include 
a space after your last formatting command, as in the following example:
{\*\cs4\additive\f0\fs{default_body_font_size_half_points}\i \sbasedon3 Italics Character Style;}

The reason for this is that the code procedurally extracts all of the formatting information 
from these styles when applying character style information.

Importantly, make sure to only indent the prolog text with tabs '\t' and not with spaces, 
as any spaces in the indentations will be retained at the very start of your document.

<h3>FURTHER READING</h3>
- Excellent and very clear reference book on RTF: 
'RTF Pocket Guide', by Sean M. Burke, published by O'Reilly in 2003.

- Comprehensive explanation of Grade I and Grade II Unified English Braille: 
The Rules of Unified English Braille, Third Edition published by the International Council on English Braille (ICEB) in 2024.

...And that's it! You can now scribble away on your Braille notebook cells and get polished documents in the end! Happy writing!
  
## ✍️ Authors <a name = "author"></a>
- 👋 Hi, I’m Louis-Philippe!
- 👀 I’m interested in natural language processing (NLP) and anything to do with words, really! 📝
- 🌱 I’m currently reading about deep learning (and reviewing the underlying math involved in coding such applications 🧮😕)
- 📫 How to reach me: By e-mail! LPBeaulieu@gmail.com 💻


## 🎉 Acknowledgments <a name = "acknowledgments"></a>
- Hat tip to [@kylelobo](https://github.com/kylelobo) for the GitHub README template!




<!---
LPBeaulieu/LPBeaulieu is a ✨ special ✨ repository because its `README.md` (this file) appears on your GitHub profile.
You can click the Preview link to take a look at your changes.
--->
