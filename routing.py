"""Auto-routing: abnormality -> line owner + quality lead by org chart.
Demo mode: all mail to avvari.kotesh@ranegroup.com. Replace OWNERS with real org chart."""
OWNERS={"SPR4.1":"avvari.kotesh@ranegroup.com","SPR8":"avvari.kotesh@ranegroup.com","FS1":"avvari.kotesh@ranegroup.com","ESA4.0":"avvari.kotesh@ranegroup.com"}
LEAD="avvari.kotesh@ranegroup.com"
def recipients(line,rate,limit=2.0):
 return [OWNERS[line],LEAD] if rate>limit else []
