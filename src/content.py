"""Words and records for the MIDA concept. Every historical fact carries a source key from SRCS."""
SRCS={
'museum':('Maine State Museum, Malaga Island curriculum (2025 update)','https://mainestatemuseum.org/learn/classroom-resources/malaga-islands/'),
'bowdoin':('Bowdoin College, The Children of Malaga Island','https://research.bowdoin.edu/children-of-malaga-island/essay/'),
'magazine':('Bowdoin Magazine, Inhabited: The Story of Malaga Island (2020)','https://www.bowdoin.edu/news/2020/11/inhabited-the-story-of-malaga-island.html'),
'ancestors':('American Ancestors, Malaga Island, Maine, Part I','https://vitabrevis.americanancestors.org/part-i-malaga-island-maine'),
'mcht':('Maine Coast Heritage Trust, Malaga Island Preserve','https://www.mcht.org/preserve/malaga/'),
'register':('Maine Coast Heritage Trust, National Register listing','https://www.mcht.org/release/malaga-island-listed-on-national-register-of-historic-places/'),
'bdn':('Bangor Daily News, July 15, 2017','https://bangordailynews.com/2017/07/15/news/monument-to-those-forcibly-removed-from-coastal-island-dedicated-at-pineland-farms/'),
'herald':('Portland Press Herald, July 14, 2017','https://www.pressherald.com/2017/07/14/acknowledging-the-scars-of-maines-malaga-island/'),
'wiki':('Wikipedia, Malaga Island','https://en.wikipedia.org/wiki/Malaga_Island'),
'spectrum':('Spectrum News Maine, August 8, 2025','https://spectrumlocalnews.com/me/maine/human-interest/2025/08/08/maine-s-malaga-island-descendants-gather-to-share-stories--plan-for-the-future'),
}
# year, heading, text, source, part
TIME=[
('1794','Benjamin Darling buys Horse Island','Benjamin Darling, a Black man who had been enslaved and then freed, buys an island near the mouth of the New Meadows River. Today it is called Harbor Island. Many Malaga families trace their line to him.',('ancestors','museum'),'Home'),
('1860s','Families make a home on Malaga','Henry Griffin and Fatima Darling Griffin, with their family, are likely the first to live on the island. Others follow. They build their houses on the east side.',('museum',),'Home'),
('1860s to 1912','A working island','For about fifty years Malaga is a fishing community of Black, white and mixed-heritage families. People fish, dig clams, raise children and teach them to read and write.',('magazine','museum'),'Home'),
('1890s','The pressure begins','Shipbuilding and fishing decline, and summer visitors arrive. Newspapers print cruel stories about the islanders, and efforts to remove them begin in Phippsburg.',('museum','magazine'),'Removal'),
('1908','A schoolhouse opens','Lessons had started in James McKinney’s home. In 1908 a schoolhouse is built with donated money, for about 15 children.',('bowdoin',),'Home'),
('December 1911','Eight residents are sent away','The State of Maine commits eight islanders to an institution in New Gloucester. It was named the Maine School for the Feeble-Minded. That was the State’s label, not a true word about the people sent there.',('museum','ancestors'),'Removal'),
('Early 1912','The State orders everyone out','The State buys the island for $400 and tells every family to be gone by July 1. It makes no plan for where they should go.',('ancestors','bowdoin'),'Removal'),
('July 1, 1912','The houses are already gone','When the State’s agent arrives, no houses are left to clear. The families had taken them down and moved them themselves.',('museum',),'Removal'),
('November 1912','The graves are opened','The State digs up the island’s cemetery and reburies the people in five caskets on the grounds of the institution in New Gloucester.',('ancestors','bowdoin'),'Removal'),
('After 1912','Families carry it quietly','The families scatter across Maine and beyond. For generations many keep their link to the island private, because prejudice followed the name.',('museum','bowdoin'),'Return'),
('2001','The island is protected','Maine Coast Heritage Trust acquires Malaga Island. In 2006 and 2007, University of Southern Maine field schools study the ground where homes stood.',('mcht','museum'),'Return'),
('2010','The State says it was wrong','The Legislature passes a resolution of “profound regret.” Later that year Governor John Baldacci apologizes to descendants on the island.',('mcht','wiki'),'Return'),
('2012','A hundred years on','The Maine State Museum opens Malaga Island, Fragmented Lives, shaped by its contact with descendants. A scholarship fund for descendants follows in 2014.',('museum','herald'),'Return'),
('2017','A memorial with their names','A granite memorial is dedicated in New Gloucester. It names the people whose graves were moved and those who died at the institution.',('bdn','herald'),'Return'),
('2023','On the National Register','Malaga Island is listed on the National Register of Historic Places after a three-year effort.',('register',),'Return'),
('Today','Descendants lead','Descendants gather, share family stories and plan what comes next.',('spectrum',),'Return'),
]
DIFFER=[
('How many people were living there in 1912?','Most accounts say about 40 to 45 people.',('museum','ancestors','bdn')),
('How many graves were moved?','One account counts 17 people, another counts 18. Both say five caskets.',('ancestors','bowdoin')),
('When did lessons start?','One source says the first summer lessons were in 1903. Another dates the teachers’ visits from 1906.',('bowdoin','museum')),
('Were the houses burned?','Some reports say so. The Maine State Museum’s research shows they were not: the families had already moved them or taken them apart.',('museum','bdn')),
]
# Family names found in the published sources above. MIDA decides the final list and every word.
NAMES=[
('Darling','Benjamin Darling bought Horse Island in 1794. Many descendants trace their line to him.',('ancestors','museum')),
('Eason','Also written Easton. A Mr. Eason is mentioned in an islander’s letter printed in the Bath Independent in March 1912.',('museum','bowdoin')),
('Griffin','Henry Griffin and Fatima Darling Griffin are likely the first family to have lived on Malaga.',('museum',)),
('Marks','The Marks family lived on Malaga until December 1911.',('bowdoin',)),
('McKinney','Also written McKenney. James McKinney opened his home for the island’s first lessons.',('bowdoin','museum')),
('Murphy','Named among descendants’ family names in published research.',('bowdoin',)),
('Tripp','Named among descendants’ family names in published research..',('bowdoin','herald')),
]
# id, title, note, type, who holds it, year, link, care note
ARCH=[
('state','Malaga Island collection','State records about the island and its people, scanned by the Maine State Archives.','Records','Maine State Archives','1800s to 1912','https://digitalarchives.maine.gov/malaga_island','These records hold private medical files and hurtful words written by officials. You may want company when you read them.'),
('harrison','Laura Harrison shares her family’s story','A descendant speaks with students from Deer Isle-Stonington.','Video','Maine State Museum','','https://mainestatemuseum.org/news-videos-and-stories/malaga-island-descendant-laura-harrison-shares-her-familys-story/',''),
('dig','Archaeology on Malaga Island','Educator Joanna Torow talks with archaeologists Rob Sanford and Nate Hamilton.','Video','Maine State Museum','','https://mainestatemuseum.org/learn/classroom-resources/malaga-islands/',''),
('everyday','Everyday Lives','An interim report on two field schools held on the island in 2006 and 2007.','Research','University of Southern Maine, shared by the Maine State Museum','2006 to 2007','https://mainestatemuseum.org/learn/classroom-resources/malaga-islands/',''),
('objects','Objects found on the island','The archaeological collection from Malaga. Researchers can ask the museum for a visit.','Objects','Maine State Museum','Before 1912','https://mainestatemuseum.org/learn/classroom-resources/malaga-islands/',''),
('children','The Children of Malaga Island','An essay on the island’s children, their school and their teachers.','Research','Bowdoin College','','https://research.bowdoin.edu/children-of-malaga-island/essay/','Quotes hurtful language from newspapers of the time.'),
('inhabited','Inhabited: The Story of Malaga Island','Descendants talk about finding out, and about being told not to ask.','Article','Bowdoin Magazine','2020','https://www.bowdoin.edu/news/2020/11/inhabited-the-story-of-malaga-island.html','Quotes hurtful language from newspapers of the time.'),
('ancestors','Malaga Island, Maine, Part I','Family lines, land records and dates from a genealogist’s point of view.','Research','American Ancestors','','https://vitabrevis.americanancestors.org/part-i-malaga-island-maine',''),
('fragmented','Malaga Island: Fragmented Lives','The book of the museum’s exhibition, by Joanna Torow, Kate McBrien and Patricia Pierce Erikson.','Book','Maine State Museum','2013','https://mainestatemuseum.org/learn/classroom-resources/malaga-islands/',''),
('memorial','The memorial in New Gloucester','A report from the day the granite memorial was dedicated.','Article','Bangor Daily News','2017','https://bangordailynews.com/2017/07/15/news/monument-to-those-forcibly-removed-from-coastal-island-dedicated-at-pineland-farms/',''),
('scars','New monument to the people of Malaga Island','Descendants speak about the memorial, and about the scholarship fund.','Article','Portland Press Herald','2017','https://www.pressherald.com/2017/07/14/acknowledging-the-scars-of-maines-malaga-island/',''),
('listing','National Register of Historic Places','How the island came to be listed.','Article','Maine Coast Heritage Trust','2023','https://www.mcht.org/release/malaga-island-listed-on-national-register-of-historic-places/',''),
('gather','Descendants gather to share stories','A report from the summer of 2025.','Article','Spectrum News Maine','2025','https://spectrumlocalnews.com/me/maine/human-interest/2025/08/08/maine-s-malaga-island-descendants-gather-to-share-stories--plan-for-the-future',''),
('atlas','Malaga Island in the Maine Atlas','A short State of Maine page on the island’s place in Maine history.','Article','Maine Secretary of State','','https://www.maine.gov/sos/maineatlas/explore-the-atlas/malaga-island','Uses the institution’s old name.'),
]
LESSONS=[
('1','Meeting Malaga Island through primary sources','What can a record tell us, and what does it leave out?','Pick one record. Who wrote it? Who does it talk about, and could they answer back?'),
('2','Looking closely at pictures','How do photographs of the island’s families differ from the way newspapers wrote about them?','Describe only what you can see. Then read the caption. What changed?'),
('3','Media, citizens and conflicting accounts','Why do two reports of the same day disagree?','Lay two accounts side by side. Mark each fact both agree on.'),
('4','Fact and fiction: Lizzie Bright and the Buckminster Boy','What did the novel change, and why does it matter?','In the novel there is a fire. What do the records say happened to the houses?'),
]
# id, title, date, start, end, where, text, picture, audience
EV=[
('circle','Online story circle','2027-03-20','14:00','15:30','Online','Bring one family story, photo or question. Listening is welcome too.','chairs','Descendants'),
('welcome','Welcome to the new website','2027-05-15','11:00','12:00','Online','A short tour of the new site, and time for questions.','desk','Everyone'),
('remember','Day of remembrance','2027-07-01','18:00','19:00','To be decided by MIDA','A quiet hour on the date the families were told to leave.','dawn','Everyone'),
('gathering','Descendant gathering','2027-08-07','10:00','16:00','To be decided by MIDA','Meet cousins, share a meal and talk about what comes next.','chairs','Descendants'),
('teachers','Workshop for teachers','2027-10-02','09:30','12:00','Online','Teaching Malaga Island with care, using the Maine State Museum’s lessons.','desk','Everyone'),
]
NEWS=[
('research','Family research is under way','Lisa Fanning is researching the families who lived on the island in 1912.','2026-12-01','path','MIDA has hired Lisa Fanning to research the genealogy of the people and families living on Malaga Island at the time of the 1912 eviction.\n\nIf Ms. Fanning contacts you about a family connection, she is doing so with MIDA’s permission.\n\n[Tell us about your family connection](connect.html)',('mcht',)),
('register','Malaga Island is on the National Register','The listing followed a three-year effort.','2023-09-19','dawn','Malaga Island was listed on the National Register of Historic Places on September 19, 2023.\n\nThe listing followed three years of work by Maine Coast Heritage Trust, with support from descendants and historians.\n\n[Read the full history](history.html)',('register',)),
('lessons','Updated lessons for the classroom','The Maine State Museum updated its Malaga Island lessons in 2025.','2025-08-01','desk','The Maine State Museum has four lesson plans about Malaga Island for grades 6 to 12. They were updated in 2025.\n\n[See the lessons and discussion questions](learn.html)',('museum',)),
]
# words the staff can change: key -> (label, page, text)
WORDS={
'home-h':('Home: headline','index.html','The families of Malaga Island are still here.'),
'home-l':('Home: introduction','index.html','In 1912 the State of Maine forced a community from its home. Their descendants are telling the story now, in their own words.'),
'july':('Home: July 1, 1912','index.html','On July 1, 1912, the State’s agent came to clear the island. The houses were already gone. The families had taken them down and moved them themselves.'),
'about':('About: who we are','about.html','The Malaga Island Descendant Alliance brings together the descendants of the families who lived on Malaga Island. Descendants decide how this history is told, what is shared, and what stays in the family.'),
'names':('Families: introduction','families.html','These are family names found in published records. If one of them is yours, there is a place for you here.'),
'donate':('Donate: introduction','donate.html','Gifts help descendants research their families, gather, and share this history with schools and visitors.'),
'visit':('Visit: introduction','visit.html','Malaga Island is a place where families lived, worked and buried their dead. Please visit as you would visit someone’s home.'),
}
ALT={
'dawn':'A small spruce-covered island across calm water at first light, with mist and a pale beach',
'shell':'A beach of crushed white shells and granite stones at low tide',
'path':'A narrow footpath through summer grass and ferns, with the sea at the end',
'chairs':'An empty circle of wooden chairs on grass beside a quiet cove',
'desk':'Grey archive boxes, an open folder and a lamp on a reading table',
'skiff':'The bow of a wooden skiff heading for a low island',
'marsh':'A salt marsh and still pond beside dark spruce trees',
'dusk':'The dark outline of an island under the last light of evening',
}
