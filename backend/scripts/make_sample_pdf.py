"""Create a small fictional product manual for testing.

It is written on purpose so that answers are SPREAD across pages and connected
by cross-references (e.g. LED colour -> error code -> part -> maintenance).
That is exactly the situation where plain RAG struggles and OKF links help.

Run:  python scripts/make_sample_pdf.py
"""

from pathlib import Path

import pymupdf

SECTIONS = [
    ("1. Introduction",
     "The AquaPure X200 is a countertop water purifier for homes and small offices. "
     "Water passes through three stages: a sediment pre-filter, an activated carbon block "
     "and an ultraviolet (UV) chamber. A control board watches flow, temperature and lamp "
     "health, and reports problems using the status light described in Section 5. "
     "Read the safety rules in Section 2 before installing the unit."),
    ("2. Safety Rules",
     "Always unplug the X200 before opening the front cover. Never look directly at the UV "
     "lamp while it is switched on, because UV-C light can damage your eyes. Do not use the "
     "purifier with water hotter than 40 degrees Celsius; hot water can deform the carbon "
     "block and will trigger a thermal shutdown. Keep the unit away from direct sunlight."),
    ("3. Installation",
     "Place the unit on a flat surface within 1.5 metres of a sink. Connect the diverter "
     "valve to the tap, then attach the inlet hose to the port marked IN. Plug in the power "
     "adapter. On first start the status light glows white for about two minutes while the "
     "system flushes. Discard the first 5 litres of water. If the light turns any other "
     "colour, see Section 5."),
    ("4. Filter System",
     "The sediment pre-filter (part SF-10) traps sand and rust. The carbon block (part CB-20) "
     "removes chlorine, taste and odour. The UV chamber contains the UV lamp (part UV-30), "
     "which kills bacteria and viruses. The lamp is protected by a quartz sleeve. A dirty "
     "quartz sleeve blocks UV light and the control board will treat this as a lamp fault."),
    ("5. Status Light",
     "The status light on the front panel shows the system state. White means normal "
     "operation. Yellow means a filter will need replacement within 30 days. Blue blinking "
     "means the unit is flushing. A red light that blinks twice and pauses means the control "
     "board has stored an error code; press and hold the button for 3 seconds to show the "
     "code on the display, then look it up in Section 6."),
    ("6. Error Codes",
     "E-01: low water pressure, check that the tap is fully open. "
     "E-03: leak detected, unplug the unit immediately. "
     "E-05: carbon block CB-20 expired. "
     "E-07: UV intensity too low. This is usually caused by an old UV lamp UV-30 or a dirty "
     "quartz sleeve; follow the lamp procedure in Section 7. "
     "E-09: thermal shutdown, the water or the room is too hot (see Section 2)."),
    ("7. Maintenance",
     "Replace the sediment pre-filter SF-10 every 6 months. Replace the carbon block CB-20 "
     "every 12 months or after 3000 litres. Replace the UV lamp UV-30 every 12 months even "
     "if it still glows, because its strength drops over time. To change the lamp, unplug "
     "the unit, wait 10 minutes for it to cool, remove the chamber cap, and clean the quartz "
     "sleeve with a soft cloth and vinegar before fitting the new lamp."),
    ("8. Troubleshooting",
     "Water tastes of chlorine: the carbon block is probably expired. Slow flow: the "
     "pre-filter is clogged. Purifier stops and the light goes red: read the error code "
     "as explained in Section 5. Unit restarts by itself on hot days: the room temperature "
     "is above the safe limit; move it to a cooler place."),
    ("9. Warranty",
     "The X200 has a two year warranty on the control board and pump. Filters and the UV "
     "lamp are consumables and are not covered. The warranty is void if the unit was used "
     "with hot water above the limit in Section 2 or opened without unplugging it."),
    ("10. Specifications",
     "Flow rate: 2 litres per minute. Power: 24 V DC, 36 W. UV lamp: 11 W, 254 nm. "
     "Operating water temperature: 5 to 40 degrees Celsius. Weight: 4.2 kg. "
     "Dimensions: 30 x 18 x 42 cm."),
]


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "samples" / "aquapure-x200-manual.pdf"
    out.parent.mkdir(exist_ok=True)

    doc = pymupdf.open()
    for title, body in SECTIONS:
        page = doc.new_page()  # one section per page, like many real manuals
        page.insert_text((72, 90), title, fontsize=20)
        page.insert_textbox(pymupdf.Rect(72, 120, 523, 770), body, fontsize=11)
        page.insert_text((290, 810), f"Page {doc.page_count}", fontsize=8)

    doc.save(out)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
