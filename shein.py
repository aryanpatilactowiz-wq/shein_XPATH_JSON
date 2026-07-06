# from parsel import Selector
# import json, os, re
# html = open(r'C:\Users\aryan.patil\Desktop\Web Scraping\XPATH\shein_sa.html', encoding='utf-8').read()
# sel = Selector(text=html)

# result = sel.xpath('//script[contains(text(), "window.gbRawData")]/text()').get()


# if result:
    
#     match = re.search(r'window\.gbRawData\s*=\s*(\{.*?\});?\s*$', result, re.DOTALL | re.MULTILINE)
#     if match:

#         result = json.loads(match.group(1))

# with open(os.path.join(r'C:\Users\aryan.patil\Desktop\Web Scraping\XPATH\sheinoutput.json'), 'w', encoding='utf-8') as f:
#     json.dump(result, f, indent=4, ensure_ascii=False)

import json
import os
from parsel import Selector


def extract_gb_raw_data(selector):
    script_content = selector.xpath(
        '//script[contains(text(), "window.gbRawData")]/text()'
    ).get()

    if not script_content:
        print("window.gbRawData script not found.")
        return None

    try:
        # Get everything after 'window.gbRawData ='
        right_side = script_content.split("window.gbRawData =", 1)[1].strip()

        # Decode only the first JSON object
        extracted_json, _ = json.JSONDecoder().raw_decode(right_side)

        return extracted_json

    except Exception as e:
        print("Extraction Error:", e)
        return None


def main():

    file_path = r"C:\Users\aryan.patil\Desktop\Web Scraping\XPATH\shein_sa.html"

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            html_content = file.read()

    except FileNotFoundError:
        print("HTML file not found.")
        return

    selector = Selector(text=html_content)

    # Handle View Source HTML (optional)
    view_source_lines = selector.xpath('//td[@class="line-content"]')

    if view_source_lines:
        reconstructed_html = "\n".join(
            "".join(line.xpath(".//text()").getall())
            for line in view_source_lines
        )
        selector = Selector(text=reconstructed_html)

    extracted_json = extract_gb_raw_data(selector)

    if extracted_json is not None:

        output_file = r"C:\Users\aryan.patil\Desktop\Web Scraping\XPATH\sheinoutput.json"

        with open(output_file, "w", encoding="utf-8") as json_file:
            json.dump(extracted_json, json_file, indent=4, ensure_ascii=False)

        print("Success!")
        print("Saved to:", output_file)

    else:
        print("Failed to extract JSON.")


if __name__ == "__main__":
    main()