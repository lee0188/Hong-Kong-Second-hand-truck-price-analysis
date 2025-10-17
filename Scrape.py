# scrape_28car_trucks_only.py
import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import re

def scrape_28car_trucks(max_vehicles=20):
    """爬取28car貨車資料（第一頁前20筆）"""
    
    # 貨車第一頁URL (h_f_ty=3 表示貨車分類)
    url = 'https://dj1jdjkadk.28car.com/sell_lst.php?h_f_ty=3&h_page=1'
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-TW,zh;q=0.9,en-US;q=0.7,en;q=0.6',
        'Referer': 'https://dj1jdjkadk.28car.com/',
        'Connection': 'keep-alive',
    }
    
    try:
        print("=" * 70)
        print("28car 貨車資料爬蟲程式")
        print("=" * 70)
        print(f"目標: 貨車第一頁前 {max_vehicles} 筆")
        print(f"URL: {url}")
        print("=" * 70)
        print()
        
        print("正在連接28car網站...")
        session = requests.Session()
        session.headers.update(headers)
        
        resp = session.get(url, timeout=15)
        resp.encoding = 'big5'
        
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP錯誤: {resp.status_code}")
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        print("✓ 網頁載入成功")
        
        # 尋找所有表格
        tables = soup.find_all('table')
        print(f"✓ 找到 {len(tables)} 個表格")
        print()
        
        vehicles_data = []
        vehicle_count = 0
        
        # 遍歷表格，每3個表格為一組（主表格+備註表格+時間表格）
        i = 0
        while i < len(tables) and vehicle_count < max_vehicles:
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
                
                # 提取車輛名稱
                vehicle_name = cells[0].get_text(strip=True)
                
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
                
                # 清理價格（移除$和逗號）
                price_text = cells[6].get_text(strip=True)
                price_clean = price_text.replace('$', '').replace(',', '')
                
                vehicle_data = {
                    '序號': vehicle_count,
                    '車輛': vehicle_name,
                    '備註': remark_text,
                    '燃料': cells[1].get_text(strip=True),
                    '座位': cells[2].get_text(strip=True),
                    '容積': cells[3].get_text(strip=True),
                    '扭動': cells[4].get_text(strip=True),
                    '年份': cells[5].get_text(strip=True),
                    '售價': price_clean,
                    '留言': cells[7].get_text(strip=True),
                    '滿意': cells[8].get_text(strip=True),
                    '更新': update_time
                }
                
                vehicles_data.append(vehicle_data)
                
                # 顯示進度（縮短車輛名稱顯示）
                display_name = vehicle_name[:35] + '...' if len(vehicle_name) > 35 else vehicle_name
                print(f"✓ [{vehicle_count:2d}/20] {display_name}")
                
                # 檢查是否達到最大數量
                if vehicle_count >= max_vehicles:
                    print(f"\n✓ 已達到目標數量: {max_vehicles} 筆")
                    break
                
            except Exception as e:
                print(f"✗ 處理表格 {i} 時出錯: {str(e)}")
            
            # 跳過接下來的2個相關表格
            i += 3
        
        if not vehicles_data:
            raise RuntimeError("未能提取任何貨車資料")
        
        print()
        print("=" * 70)
        print(f"✓ 成功提取 {len(vehicles_data)} 筆貨車資料")
        print("=" * 70)
        
        # 建立DataFrame
        df = pd.DataFrame(vehicles_data)
        
        return df
    
    except Exception as e:
        print(f"\n✗ 爬取失敗: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def save_to_excel(df, filename='Result.xlsx'):
    """儲存為Excel檔案"""
    try:
        # 確保欄位順序
        columns_order = ['序號', '車輛', '備註', '燃料', '座位', '容積', 
                        '扭動', '年份', '售價', '留言', '滿意', '更新']
        
        # 重新排序並填充缺失欄位
        for col in columns_order:
            if col not in df.columns:
                df[col] = ''
        
        df = df[columns_order]
        
        # 儲存Excel
        with pd.ExcelWriter(filename, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='貨車資料')
            
            workbook = writer.book
            worksheet = writer.sheets['貨車資料']
            
            # 表頭格式
            header_format = workbook.add_format({
                'bold': True,
                'bg_color': '#D7E4BD',
                'border': 1,
                'align': 'center',
                'valign': 'vcenter',
                'font_size': 11
            })
            
            # 一般儲存格格式
            cell_format = workbook.add_format({
                'border': 1,
                'valign': 'top',
                'text_wrap': True,
                'font_size': 10
            })
            
            # 數字格式（右對齊）
            number_format = workbook.add_format({
                'border': 1,
                'align': 'right',
                'valign': 'vcenter',
                'font_size': 10
            })
            
            # 設定欄寬
            column_widths = {
                'A:A': 6,    # 序號
                'B:B': 28,   # 車輛
                'C:C': 65,   # 備註
                'D:D': 8,    # 燃料
                'E:E': 7,    # 座位
                'F:F': 10,   # 容積
                'G:G': 9,    # 扭動
                'H:H': 7,    # 年份
                'I:I': 12,   # 售價
                'J:J': 7,    # 留言
                'K:K': 7,    # 滿意
                'L:L': 13    # 更新
            }
            
            for col_range, width in column_widths.items():
                worksheet.set_column(col_range, width)
            
            # 設定行高
            worksheet.set_default_row(28)
            worksheet.set_row(0, 22)  # 表頭行高
            
            # 凍結首行
            worksheet.freeze_panes(1, 0)
            
            # 套用格式到表頭
            for col_num, value in enumerate(df.columns.values):
                worksheet.write(0, col_num, value, header_format)
        
        print(f"\n✓ 資料已儲存至: {filename}")
        print(f"  - 工作表: 貨車資料")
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
    print()
    
    # 爬取貨車第一頁前20筆資料
    df = scrape_28car_trucks(max_vehicles=20)
    
    if df is not None and len(df) > 0:
        # 顯示統計資訊
        print("\n" + "=" * 70)
        print("資料統計:")
        print("=" * 70)
        print(f"總筆數: {len(df)}")
        print(f"年份範圍: {df['年份'].min()} - {df['年份'].max()}")
        
        # 顯示前3筆預覽
        print("\n" + "=" * 70)
        print("資料預覽（前3筆）:")
        print("=" * 70)
        print()
        
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', 35)
        
        preview_df = df.head(3)[['序號', '車輛', '年份', '售價', '燃料', '座位']]
        print(preview_df.to_string(index=False))
        
        # 儲存Excel
        print("\n" + "=" * 70)
        print("正在儲存Excel檔案...")
        print("=" * 70)
        
        if save_to_excel(df, 'Result.xlsx'):
            print("\n" + "=" * 70)
            print("✓ 所有任務完成！")
            print("=" * 70)
            print()
            print("📁 檔案名稱: Result.xlsx")
            print("📊 工作表名: 貨車資料")
            print(f"🚚 資料筆數: {len(df)} 筆")
            print(f"📋 欄位數量: {len(df.columns)} 個")
            print()
            print("欄位清單:")
            for i, col in enumerate(df.columns, 1):
                print(f"  {i:2d}. {col}")
            print()
        else:
            print("\n✗ 儲存失敗")
            return 1
    else:
        print("\n✗ 未能取得資料")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
