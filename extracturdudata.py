import json
import os

def get_path(data, path, default=None):

    if not path:
        return default

    current = data
    # Split on '.' first, then pull out any [index] pieces from each part
    for part in path.split('.'):
        # A part can look like "sku_list[0]" or "sku_list[0][1]"
        key = part
        indices = []
        while '[' in key and key.endswith(']'):
            key, idx_str = key[:key.index('[')], key[key.index('[') + 1:-1]
            indices.insert(0, idx_str)
            remainder = part[part.index('['):]
            break

        base = part.split('[')[0]
        bracket_parts = part[len(base):]
        idx_list = []
        temp = bracket_parts
        while temp.startswith('['):
            end = temp.index(']')
            idx_list.append(temp[1:end])
            temp = temp[end + 1:]

        if base:
            if isinstance(current, dict):
                current = current.get(base, default if not idx_list else {})
            else:
                return default
            if current is None:
                return default

        for idx in idx_list:
            try:
                idx = int(idx)
                if isinstance(current, list) and 0 <= idx < len(current):
                    current = current[idx]
                else:
                    return default
            except (ValueError, TypeError):
                return default
            if current is None:
                return default

    return current


def get_list(data, path):
    value = get_path(data, path, default=[])
    return value if isinstance(value, list) else []

def extract_json_data(source_json_path):

    with open(source_json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    result = {}

    result["goods_id"] = get_path(data, "modules.saleAttr.multiLevelSaleAttribute.goods_id")
    result["goods_sn"] = get_path(data, "modules.saleAttr.multiLevelSaleAttribute.skc_name")
    result["title_ar"] = get_path(data, "modules.productInfo.goods_name")
    result["category"] = get_path(data, "modules.productInfo.cate_name")
    result["brand"] = get_path(data, "modules.brandDetailInfo.brand_select_info.select_name")
    result["store_name"] = get_path(data, "modules.storeInfo.title")
    result["total_stock"] = get_path(data, "modules.productInfo.stock")

    result["price"] = {
        "sale_price_sar": get_path(
            data, "modules.saleAttr.multiLevelSaleAttribute.sku_list[0].priceInfo.salePrice.amount"),
        "sale_price_usd": get_path(
            data, "modules.saleAttr.multiLevelSaleAttribute.sku_list[0].priceInfo.salePrice.usdAmount"),
        "retail_price_sar": get_path(
            data, "modules.saleAttr.multiLevelSaleAttribute.sku_list[0].priceInfo.retailPrice.amount"),
    }

    size_info_list = get_list(data, "modules.saleAttr.sizeInfo.sizeInfo")
    result["sizes_available"] = [
        s.get("attr_value_name") for s in size_info_list if isinstance(s, dict)
    ]

    sku_list = get_list(data, "modules.saleAttr.multiLevelSaleAttribute.sku_list")
    skus = []
    for i, sku in enumerate(sku_list):
        if not isinstance(sku, dict):
            continue
        # matching size comes from sizeInfo at the same index, if it exists
        size_name = None
        if i < len(size_info_list) and isinstance(size_info_list[i], dict):
            size_name = size_info_list[i].get("attr_value_name")

        skus.append({
            "sku_code": sku.get("sku_code"),
            "size": size_name,
            "stock": sku.get("stock"),
            "price_sar": get_path(sku, "priceInfo.salePrice.amount"),
            "price_usd": get_path(sku, "priceInfo.salePrice.usdAmountWithSymbol"),
        })
    result["skus"] = skus

    attr_value_list = get_list(
        data, "modules.saleAttr.multiLevelSaleAttribute.skc_sale_attr[0].attr_value_list"
    )
    size_chart_cm = []
    for attr_value in attr_value_list:
        if not isinstance(attr_value, dict):
            continue
        bind_data = get_path(attr_value, "attrDescPopUp[0].bindAttrData", default=[])
        if not isinstance(bind_data, list):
            bind_data = []

        def bind_cm(idx):
            if idx < len(bind_data) and isinstance(bind_data[idx], dict):
                return bind_data[idx].get("attrNameValueCm")
            return None

        size_chart_cm.append({
            "size": attr_value.get("attr_value_name"),
            "shoulder_cm": bind_cm(0),
            "bust_cm": bind_cm(1),
            "length_cm": bind_cm(2),
            "sleeve_length_cm": bind_cm(3),
            "bicep_length_cm": bind_cm(4),
            "cuff_cm": bind_cm(5),
        })
    result["size_chart_cm"] = size_chart_cm

    color_info_list = get_list(data, "modules.saleAttr.mainSaleAttribute.info")
    colors = []
    for i, color in enumerate(color_info_list):
        if not isinstance(color, dict):
            continue
        is_current = None
        if i < len(sku_list) and isinstance(sku_list[i], dict):
            is_current = sku_list[i].get("isSwitchRelatedSku")

        colors.append({
            "color_name_ar": color.get("attr_value"),
            "goods_id": color.get("goods_id"),
            "goods_sn": color.get("goods_sn"),
            "image": color.get("goods_image"),
            "url_name": color.get("goods_url_name"),
            "is_current": is_current,
        })
    result["colors"] = colors

    material_list = get_list(data, "modules.productInfo.materialExposed.materialInfoList")
    result["material"] = [
        {"name": m.get("attrName"), "value": m.get("attrValue")}
        for m in material_list if isinstance(m, dict)
    ]

    detail_list = get_list(data, "modules.productInfo.productDescriptionInfo.productDetails")
    result["product_attributes"] = [
        {
            "name_ar": d.get("attr_name"),
            "value_ar": d.get("attr_value"),
            "name_en": d.get("attr_name_en"),
            "value_en": d.get("attr_value_en"),
        }
        for d in detail_list if isinstance(d, dict)
    ]

    # ---- Canonical URL name (last color entry, per the template) -------------
    if color_info_list and isinstance(color_info_list[-1], dict):
        result["canonical_url_name"] = color_info_list[-1].get("goods_url_name")
    else:
        result["canonical_url_name"] = None

    return result

if __name__ == "__main__":
    SOURCE_PATH = r"C:\Users\aryan.patil\Desktop\Web Scraping\XPATH\sheinoutput.json"
    OUTPUT_PATH = r"C:\Users\aryan.patil\Desktop\Web Scraping\XPATH\sheinoutput_revised.json"

    extracted = extract_json_data(SOURCE_PATH)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(extracted, f, indent=4, ensure_ascii=False)

    print(f"Output saved successfully to: {OUTPUT_PATH}")