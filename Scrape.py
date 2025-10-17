# scrape_28car_final.py
import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import re

def extract_contact_info(text):
    """從備註中提取聯絡資訊"""
    # 提取電話
    phone_match = re.search(r'電話[:：]?\s*(\d{8})', text)
    phone = phone_match.group(1) if phone_match else ''
    
    # 提取電郵
    email_match = re.search(r'電郵[:：]?\s*([\w\.-]+@[\w\.-]+)', text)
    email = email_match.group(1) if email_match else ''
    
    # 提取姓名（在電話或電郵之前的部分）
    if phone or email:
        name_match = re.search(r'[，,]([^，,]+?)(?:電話|電郵)', text)
        name = name_match.group(1).strip() if name_match else ''
    else:
        name = ''
    
    return text, phone, email, name


def scrape_28car_data(url, max_vehicles=None):
    """爬取28car車輛資料"""
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-TW,zh;q=0.9',
        'Referer': 'https://dj1jdjkadk.28car.com/',
    }
    
    try:
        print("正在連接28car網站...")
        session = requests.Session()
        session.headers.update(headers)
        
        resp = session.get(url, timeout=15)
        resp.encoding = 'big5'
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        print("✓ 網頁載入成功")
        
        # 尋找所有表格
        tables = soup.find_all('table')
        print(f"找到 {len(tables)} 個表格")
        
        vehicles_data = []
        vehicle_count = 0
        
        # 遍歷表格，每3個表格為一組（主表格+備註表格+時間表格）
        i = 0
        while i < len(tables):
            table = tables[i]
            rows = table.find_all('tr')
            
            # 檢查是否為車輛資料表格（5行結構）
            if len(rows) != 5:
                i += 1
                continue
            
            # 檢查表頭是否包含車輛資訊
            header_text = rows[0].get_text()
            if not any(keyword in header_text for keyword in ['汽油', '柴油', '混能', '電動', 'cc']):
                i += 1
                continue
            
            try:
                # 提取第一行（基本資料）
                data_row = rows[1]
                cells = data_row.find_all('td')
                
                if len(cells) < 9:
                    i += 1
                    continue
                
                # 提取第二行（備註）
                remark_row = rows[2]
                remark_cells = remark_row.find_all('td')
                remark_text = remark_cells[0].get_text(strip=True) if remark_cells else ''
                
                # 提取第三行（更新時間）
                time_row = rows[3]
                time_cells = time_row.find_all('td')
                update_time = time_cells[0].get_text(strip=True) if time_cells else ''
                
                # 組裝資料
                vehicle_count += 1
                
                vehicle_data = {
                    '序號': vehicle_count,
                    '車輛': cells[0].get_text(strip=True),
                    '備註': remark_text,
                    '燃料': cells[1].get_text(strip=True),
                    '座位': cells[2].get_text(strip=True),
                    '容積': cells[3].get_text(strip=True),
                    '扭動': cells[4].get_text(strip=True),
                    '年份': cells[5].get_text(strip=True),
                    '售價': cells[6].get_text(strip=True).replace('$', '').replace(',', ''),
                    '留言': cells[7].get_text(strip=True),
                    '滿意': cells[8].get_text(strip=True),
                    '更新': update_time
                }
                
                vehicles_data.append(vehicle_data)
                
                print(f"✓ 已提取第 {vehicle_count} 筆: {vehicle_data['車輛']}")
                
                # 檢查是否達到最大數量
                if max_vehicles and vehicle_count >= max_vehicles:
                    print(f"\n已達到最大提取數量: {max_vehicles}")
                    break
                
            except Exception as e:
                print(f"✗ 處理表格 {i} 時出錯: {str(e)}")
            
            # 跳過接下來的2個相關表格
            i += 3
        
        if not vehicles_data:
            raise RuntimeError("未能提取任何車輛資料")
        
        print(f"\n成功提取 {len(vehicles_data)} 筆車輛資料")
        
        # 建立DataFrame
        df = pd.DataFrame(vehicles_data)
        
        return df
    
    except Exception as e:
        print(f"✗ 爬取失敗: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def save_to_excel(df, filename='Result.xlsx'):
    """儲存為Excel檔案"""
    try:
        # 確保欄位順序與您的範例一致
        columns_order = ['序號', '車輛', '備註', '燃料', '座位', '容積', 
                        '扭動', '年份', '售價', '留言', '滿意', '更新']
        
        # 重新排序並填充缺失欄位
        for col in columns_order:
            if col not in df.columns:
                df[col] = ''
        
        df = df[columns_order]
        
        # 儲存Excel
        with pd.ExcelWriter(filename, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Sheet1')
            
            workbook = writer.book
            worksheet = writer.sheets['Sheet1']
            
            # 表頭格式
            header_format = workbook.add_format({
                'bold': True,
                'bg_color': '#D7E4BD',
                'border': 1,
                'align': 'center',
                'valign': 'vcenter'
            })
            
            # 一般儲存格格式
            cell_format = workbook.add_format({
                'border': 1,
                'valign': 'top',
                'text_wrap': True
            })
            
            # 設定欄寬
            column_widths = {
                'A:A': 6,    # 序號
                'B:B': 22,   # 車輛
                'C:C': 55,   # 備註
                'D:D': 8,    # 燃料
                'E:E': 7,    # 座位
                'F:F': 10,   # 容積
                'G:G': 8,    # 扭動
                'H:H': 7,    # 年份
                'I:I': 12,   # 售價
                'J:J': 7,    # 留言
                'K:K': 7,    # 滿意
                'L:L': 13    # 更新
            }
            
            for col_range, width in column_widths.items():
                worksheet.set_column(col_range, width)
            
            # 設定行高
            worksheet.set_default_row(20)
        
        print(f"\n✓ 資料已儲存至: {filename}")
        print(f"  - 總筆數: {len(df)}")
        print(f"  - 欄位數: {len(df.columns)}")
        
        return True
        
    except Exception as e:
        print(f"✗ 儲存Excel失敗: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主程式"""
    print("=" * 70)
    print("28car 車輛資料爬蟲程式")
    print("=" * 70)
    print()
    
    # 設定URL
    url = 'https://dj1jdjkadk.28car.com/sell_lst.php'
    
    # 爬取資料（可設定max_vehicles限制數量，None表示全部）
    print("開始爬取資料...\n")
    df = scrape_28car_data(url, max_vehicles=None)
    
    if df is not None and len(df) > 0:
        # 顯示前5筆預覽
        print("\n" + "=" * 70)
        print("資料預覽（前5筆）:")
        print("=" * 70)
        
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', 50)
        
        print(df.head(5).to_string(index=False))
        
        # 儲存Excel
        print("\n" + "=" * 70)
        print("正在儲存Excel檔案...")
        print("=" * 70)
        
        if save_to_excel(df, 'Result.xlsx'):
            print("\n" + "=" * 70)
            print("✓ 所有任務完成！")
            print("=" * 70)
            print(f"\n檔案已儲存為: Result.xlsx")
            print(f"共 {len(df)} 筆車輛資料")
        else:
            print("\n✗ 儲存失敗")
            return 1
    else:
        print("\n✗ 未能取得資料")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
