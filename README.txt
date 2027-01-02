=========================================================================================================
README
=========================================================================================================
BrailleReader is a tool allowing you to perform Optical Character Recognition (OCR) of scanned Braille 
text written with a pen or pencil on special pages in JPEG format. A neat feature of this app is that 
you include Rich Text Formatting (RTF) commands to include formatting information such as italics, bold, 
underline, caps and smallcaps. You may also include RTF commands for line, paragraph, page and section 
breaks. This turns a sheet of paper in your very own analog word processor (thanks to RTF)!

=========================================================================================================
GENERAL INFORMATION
=========================================================================================================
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
comparing apples to apples in terms of the darkness of the Braille cell lines and scan resolution). 
The code will then determine the average grayscale value (a value between 0 (black) and 255 (white)) 
of all the subcells found on the page. It helps to keep the fairly light default line color of the 
Braille cells, such that your Braille dots stand out nicely against them. This way, when you draw a 
dot in a subcell, it will bring the average grayscale value of that subcell to a much lower (darker) 
value, and will be more likely to be detected as a dot by the code.

You may tune the grayscale threshold below which a subcell is deemed to contain a Braille dot by 
changing the value of the 'Braille Dot Detection Multiplier' in the option (2) of the Scans Processing
Settings Menu (option (3) of the Main Menu). This multiplier represents how many standard deviations 
of the distribution of blank subcell grayscale values will be subtracted from the average grayscale 
value. A larger positive value of the multiplier will select for darker subcells in order for them 
to be selected as Braille dots. However, selecting too large a value will result in some Braille 
dots to fail to be detected, as they are too light to meet the cutoff threshold. You may need to 
play a little bit with that depending on the darkness of your lines and Braille dots. Again, it 
helps to have nice dark Braille dots and fairly faint lines, such that the dots stand out more.

When using 0.7 mm HB mechanical pencil leads to write Braille dots with the default Braille cell 
line color of rgb(225, 225, 225), a 'Braille Dot Detection Multiplier' setting of around 20
gave me good OCR accuracy for pages scanned at 200 dpi with a normal scanner lightness setting.
Also, the default BrailleReader brightness setting of 20 allowed to bleach out smudges on the 
page from erasing pencil marks. 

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

=========================================================================================================
SCANNING THE BRAILLE PAGES
=========================================================================================================
When scanning in **duplex mode** (two-sided scans) or scanning pages that have writing only on one side, 
no special measures need to be taken with respect to the JPEG file names, as long as they all share the 
same base file name and only differ by the numbered suffix that will be added by the scanner 
(e.g., 'my_text.jpg', 'my_text0001.jpg', etc.).

However, when scanning pages on which you have written on both sides in **simplex mode** (one-sided scans),
first scan the right-hand pages by specifying a file name that doesn't start with 'back' (more on that in 
a bit). **Once the odd pages are scanned**, you would simply **recover the stack of pages without reordering
it and scan the reverse pages with the same file name, but now preceded by 'back_'**. The code will 
automatically collate the left- and right-hand pages in the right order when performing OCR predictions, 
so you can just scan the recovered stack of pages as-is without reordering it. You will then need to 
set the 'Auto Collate Mode' ON by pressing press 't' key while in the 'Scan Processing Settings Menu'.

For example, your first scanned right-hand page file name would be 'my_text-.jpg' and your first scanned
left-hand page (the back side of the last odd page) file name would be 'back_my_text-.jpg'.

=========================================================================================================
WHAT TO DO IN CASE OF POOR OCR ACCURACY
=========================================================================================================
If you observe a lot of gibberish on your RTF or TXT file containing the OCR results, you should check
a few things:

1- Check the segmentation results (green rectangles in the JPEG files created in the 'JPEG images with rectangles'
subfolder of the 'Scans' folder). You might need to rescan a page if it wasn't segmented properly.
2- It might seem a little excessive, however I have encountered printer problems whereby the page was 
near-perfectly straight at the top of the page and then rather tilted in the bottom of the page, meaning 
that the page printed unevenly (it became tilted in the middle of printing). The code locates the page 
tilt based on the black squares in the top corners of the pages. If the page tilt changes mid-printing 
for any reason, then the code cannot possibly deal with that, as there are two or more different tilts 
on the page. A solution would be to scan a stack of empty Braille cell grids and make sure that the 
segmentation results are good for each and every one of the pages by making sure that the green rectangles
line up with the cells at the top, bottom, left and right cells of every page before writing anything on them. 
That way, you would be positive that the pages are in a useable state before investing considerable time 
writing on them. You might want to set the BrailleReader 'Brightness' setting to zero when checking your 
blank notebook page segmentation, so that you could easily see the empty Braille cell lines. 
3- Try to increase the value of 'Braille Dot Detection Multiplier'. If the value of 'Braille Dot Detection Multiplier'
is too low, then you will see false positives (i.e., some subcells that really do not contain any Braille dots 
will meet the threshold for dot detection, as any slight smudge on the page could fall below it). Do not overdo it,
however, as you do not want the threshold to be so high that some of your dots are not picked up by the code.
4- Try to increase the brightness value to deal with smudges left over from erasing pencil marks on the page.

=========================================================================================================
BRAILLE JSON FILES
=========================================================================================================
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

=========================================================================================================
AUTOMATIC TYPO REMOVAL
=========================================================================================================
'Typos Braille Designator' ('⠿⠿'): The sequence of Braille characters that will automatically be removed by the code.
Should you write Braille in ink, you could simply fill the typo with dots and include another full cell after it.

=========================================================================================================
NUMERIC CHARACTERS
=========================================================================================================
Any consecutive sequence of Braille characters between a-j and decimal points ('.' in English), 
thousandths separators (',' in English) or numeric fraction lines ('/'), of which sequence is 
preceded by a numeric mode indicator Braille character ('⠼') will be transcribed in numeric format.
For example, '⠼⠁⠃⠉⠂⠙⠑⠋⠲⠛⠓' would be transcribed to '123,456.78', and '⠼⠁⠌⠃' would be transcribed to '1/2'.

'Numeric Fraction Line' ('⠌', '/')
'Decimal Point Character' ('⠲', '.')
'Thousandths Separator Character' ('⠂', ',')

=========================================================================================================
UPPERCASE CHARACTERS (ALL LANGUAGES), UPPERCASE WORDS AND PASSAGES (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
=========================================================================================================
'Uppercase Prefix' ('⠠'): The uppercase prefix that may be used before a Braille letter in order to capitalize it, 
or before a word ('⠠⠠') to capitalize the entire word (or up to the capitalization terminator symbol ('⠠⠄'), 
or before a passage ('⠠⠠⠠') to capitalize every letter up to the capitalization terminator symbol.
The uppercase typeform indicators are mapped to the character style number 5 
in the RTF prolog ('{\*\cs5\additive\f0\caps \sbasedon3 Caps Character Style;}' by default).

Should you be using a Braille version other than Unified English Braille (UEB), you could possibly need 
to change the value of the key 'Uppercase Prefix' in the Braille JSON dictionaries.

=========================================================================================================
RTF CHARACTER FORMATTING COMMANDS IN BRAILLE (ALL LANGUAGES)
=========================================================================================================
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

=========================================================================================================
A NOTE ON OPTIONAL SPACES FOLLOWING RTF COMMANDS
=========================================================================================================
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

=========================================================================================================
TYPEFORM INDICATORS FOR ITALICS, BOLD, UNDERLINE AND SCRIPT (ONLY IN UNIFIED ENGLISH BRAILLE (UEB))
=========================================================================================================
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

=========================================================================================================
OTHER RTF COMMANDS IN BRAILLE (ALL LANGUAGES)
=========================================================================================================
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

=========================================================================================================
PROLOG FILE
=========================================================================================================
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

=========================================================================================================
FURTHER READING
=========================================================================================================
- Excellent and very clear reference book on RTF: 
'RTF Pocket Guide', by Sean M. Burke, published by O'Reilly in 2003.

- Comprehensive explanation of Grade I and Grade II Unified English Braille: 
The Rules of Unified English Braille, Third Edition published by the International Council on English Braille (ICEB) in 2024.
=========================================================================================================

...And that's it! You can now scribble away on your Braille notebook cells and get polished documents in the end! Happy writing!