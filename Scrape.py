# scrape_28car_trucks_all_pages.py
import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import time
import random
import re

def scrape_28car_trucks_page(page_num, session, retry_count=0, max_retries=3):
    """爬取指定頁面的貨車資料（含重試機制）"""
    
    url = f'https://dj1jdjkadk.28car.com/sell_lst.php?h_f_ty=3&h_page={page_num}'
    
    try:
        # 增加timeout時間
        resp = session.get(url, timeout=20)
        resp.encoding = 'big5'
        
        if resp.status_code != 200:
            if retry_count < max_retries:
                wait_time = (retry_count + 1) * 2
                print(f"  ⚠ 頁面 {page_num} HTTP {resp.status_code}，{wait_time}秒後重試...")
                time.sleep(wait_time)
                return scrape_28car_trucks_page(page_num, session, retry_count + 1, max_retries)
            else:
                print(f"  ✗ 頁面 {page_num} HTTP錯誤: {resp.status_code}")
                return None
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # 尋找所有表格
        tables = soup.find_all('table')
        
        if not tables:
            if retry_count < max_retries:
                wait_time = (retry_count + 1) * 2
                print(f"  ⚠ 頁面 {page_num} 無表格，{wait_time}秒後重試...")
                time.sleep(wait_time)
                return scrape_28car_trucks_page(page_num, session, retry_count + 1, max_retries)
            else:
                print(f"  ✗ 頁面 {page_num} 找不到表格")
                return None
        
        vehicles_data = []
        
        # 遍歷表格，每3個表格為一組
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
                
                # 清理價格（移除$和逗號）
                price_text = cells[6].get_text(strip=True)
                price_clean = price_text.replace('$', '').replace(',', '')
                
                vehicle_data = {
                    '車輛': vehicle_name,
                    '備註': remark_text,
                    '燃料': cells[1].get_text(strip=True),
                    '座位': cells[2].get_text(strip=True),
                    '容積': cells[3].get_text(strip=True),
                    '扭動': cells[4].get_text(strip=True),
                    '年份': cells[5].get_text(strip=True),
                    '售價': price_clean,
                    '留言': cells[7].get_text(strip=True),
                    '瀏覽': cells[8].get_text(strip=True),
                    '更新': update_time,
                    '頁碼': page_num
                }
                
                vehicles_data.append(vehicle_data)
                
            except Exception as e:
                # 不顯示個別表格錯誤，避免輸出過多
                pass
            
            # 跳過接下來的2個相關表格
            i += 3
        
        # 如果該頁沒有提取到任何資料，嘗試重試
        if not vehicles_data and retry_count < max_retries:
            wait_time = (retry_count + 1) * 2
            print(f"  ⚠ 頁面 {page_num} 無資料，{wait_time}秒後重試...")
            time.sleep(wait_time)
            return scrape_28car_trucks_page(page_num, session, retry_count + 1, max_retries)
        
        return vehicles_data
        
    except requests.exceptions.Timeout:
        if retry_count < max_retries:
            wait_time = (retry_count + 1) * 3
            print(f"  ⚠ 頁面 {page_num} 連線逾時，{wait_time}秒後重試...")
            time.sleep(wait_time)
            return scrape_28car_trucks_page(page_num, session, retry_count + 1, max_retries)
        else:
            print(f"  ✗ 頁面 {page_num} 連線逾時（已重試{max_retries}次）")
            return None
            
    except requests.exceptions.ConnectionError:
        if retry_count < max_retries:
            wait_time = (retry_count + 1) * 3
            print(f"  ⚠ 頁面 {page_num} 連線錯誤，{wait_time}秒後重試...")
            time.sleep(wait_time)
            return scrape_28car_trucks_page(page_num, session, retry_count + 1, max_retries)
        else:
            print(f"  ✗ 頁面 {page_num} 連線錯誤（已重試{max_retries}次）")
            return None
            
    except Exception as e:
        if retry_count < max_retries:
            wait_time = (retry_count + 1) * 2
            print(f"  ⚠ 頁面 {page_num} 發生錯誤，{wait_time}秒後重試...")
            time.sleep(wait_time)
            return scrape_28car_trucks_page(page_num, session, retry_count + 1, max_retries)
        else:
            print(f"  ✗ 頁面 {page_num} 爬取失敗: {str(e)}")
            return None


def scrape_all_trucks(total_pages=91, start_page=1):
    """爬取所有頁面的貨車資料"""
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-TW,zh;q=0.9,en-US;q=0.7,en;q=0.6',
        'Accept-Encoding': 'gzip, deflate',
        'Referer': 'https://dj1jdjkadk.28car.com/',
        'Connection': 'keep-alive',
        'Cache-Control': 'max-age=0',
    }
    
    print("=" * 70)
    print("28car 貨車資料爬蟲程式（全部頁面 - 優化版）")
    print("=" * 70)
    print(f"目標頁數: {start_page} - {total_pages} 頁")
    print(f"重試機制: 每頁最多重試 3 次")
    print(f"延遲設定: 2-4 秒隨機延遲")
    print(f"預估時間: 約 {total_pages * 3 / 60:.1f} 分鐘")
    print("=" * 70)
    print()
    
    session = requests.Session()
    session.headers.update(headers)
    
    all_vehicles = []
    success_pages = 0
    failed_pages = []
    
    start_time = time.time()
    
    for page_num in range(start_page, total_pages + 1):
        print(f"[{page_num:2d}/{total_pages}] 正在爬取第 {page_num} 頁...", end=' ')
        
        vehicles = scrape_28car_trucks_page(page_num, session)
        
        if vehicles is not None and len(vehicles) > 0:
            all_vehicles.extend(vehicles)
            success_pages += 1
            print(f"✓ 成功 ({len(vehicles)} 筆)")
        elif vehicles is not None and len(vehicles) == 0:
            # 頁面存在但沒有資料（可能是最後幾頁）
            success_pages += 1
            print(f"✓ 成功 (0 筆)")
        else:
            failed_pages.append(page_num)
            print(f"✗ 失敗")
        
        # 每10頁顯示進度統計
        if page_num % 10 == 0:
            elapsed = time.time() - start_time
            avg_time = elapsed / (page_num - start_page + 1)
            remaining = (total_pages - page_num) * avg_time
            print(f"  📊 進度: {page_num}/{total_pages} ({page_num/total_pages*100:.1f}%) | "
                  f"已收集: {len(all_vehicles):,} 筆 | "
                  f"成功率: {success_pages/(page_num-start_page+1)*100:.1f}% | "
                  f"預估剩餘: {remaining/60:.1f} 分鐘")
        
        # 隨機延遲 2-4 秒，模擬人類行為
        delay = random.uniform(2.0, 4.0)
        time.sleep(delay)
    
    elapsed_time = time.time() - start_time
    
    print()
    print("=" * 70)
    print("爬取完成統計:")
    print("=" * 70)
    print(f"✓ 成功頁數: {success_pages}/{total_pages} ({success_pages/total_pages*100:.1f}%)")
    print(f"✓ 總資料筆數: {len(all_vehicles):,}")
    print(f"✓ 平均每頁: {len(all_vehicles)/success_pages:.1f} 筆" if success_pages > 0 else "")
    print(f"✓ 總耗時: {elapsed_time/60:.2f} 分鐘")
    
    if failed_pages:
        print(f"✗ 失敗頁數: {len(failed_pages)} 頁")
        print(f"  失敗頁碼: {failed_pages}")
        print()
        print("  💡 提示: 可以重新執行程式只爬取失敗的頁面")
    
    print("=" * 70)
    
    if not all_vehicles:
        raise RuntimeError("未能提取任何資料")
    
    # 建立DataFrame並加上序號
    df = pd.DataFrame(all_vehicles)
    df.insert(0, '序號', range(1, len(df) + 1))
    
    return df, failed_pages


def retry_failed_pages(failed_pages):
    """重新爬取失敗的頁面"""
    if not failed_pages:
        return None
    
    print()
    print("=" * 70)
    print(f"重新爬取失敗的 {len(failed_pages)} 個頁面...")
    print("=" * 70)
    print()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-TW,zh;q=0.9,en-US;q=0.7,en;q=0.6',
        'Referer': 'https://dj1jdjkadk.28car.com/',
        'Connection': 'keep-alive',
    }
    
    session = requests.Session()
    session.headers.update(headers)
    
    all_vehicles = []
    success_count = 0
    
    for i, page_num in enumerate(failed_pages, 1):
        print(f"[{i}/{len(failed_pages)}] 重試第 {page_num} 頁...", end=' ')
        
        vehicles = scrape_28car_trucks_page(page_num, session, max_retries=5)
        
        if vehicles is not None and len(vehicles) > 0:
            all_vehicles.extend(vehicles)
            success_count += 1
            print(f"✓ 成功 ({len(vehicles)} 筆)")
        else:
            print(f"✗ 仍然失敗")
        
        # 更長的延遲
        time.sleep(random.uniform(3.0, 5.0))
    
    print()
    print(f"✓ 重試成功: {success_count}/{len(failed_pages)} 頁")
    print(f"✓ 補充資料: {len(all_vehicles):,} 筆")
    
    if all_vehicles:
        df = pd.DataFrame(all_vehicles)
        return df
    return None


def save_to_excel(df, filename='Result.xlsx'):
    """儲存為Excel檔案"""
    try:
        # 確保欄位順序
        columns_order = ['序號', '車輛', '備註', '燃料', '座位', '容積', 
                        '扭動', '年份', '售價', '留言', '瀏覽', '更新', '頁碼']
        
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
                'K:K': 7,    # 瀏覽
                'L:L': 13,   # 更新
                'M:M': 6     # 頁碼
            }
            
            for col_range, width in column_widths.items():
                worksheet.set_column(col_range, width)
            
            # 設定行高
            worksheet.set_default_row(28)
            worksheet.set_row(0, 22)
            
            # 凍結首行和前兩列
            worksheet.freeze_panes(1, 2)
            
            # 套用格式到表頭
            for col_num, value in enumerate(df.columns.values):
                worksheet.write(0, col_num, value, header_format)
            
            # 加入篩選功能
            worksheet.autofilter(0, 0, len(df), len(df.columns) - 1)
        
        print(f"\n✓ 資料已儲存至: {filename}")
        print(f"  - 工作表: 貨車資料")
        print(f"  - 總筆數: {len(df):,}")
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
    
    try:
        # 第一輪：爬取所有91頁
        df, failed_pages = scrape_all_trucks(total_pages=91, start_page=1)
        
        # 第二輪：重試失敗的頁面
        if failed_pages:
            retry_df = retry_failed_pages(failed_pages)
            if retry_df is not None:
                # 合併資料
                df = pd.concat([df, retry_df], ignore_index=True)
                # 重新編號
                df['序號'] = range(1, len(df) + 1)
                print(f"\n✓ 合併後總筆數: {len(df):,}")
        
        if df is not None and len(df) > 0:
            # 顯示統計資訊
            print("\n" + "=" * 70)
            print("最終資料統計:")
            print("=" * 70)
            print(f"總筆數: {len(df):,}")
            print(f"年份範圍: {df['年份'].min()} - {df['年份'].max()}")
            print(f"頁碼範圍: 第 {df['頁碼'].min()} - {df['頁碼'].max()} 頁")
            print(f"涵蓋頁數: {df['頁碼'].nunique()} 頁")
            
            # 燃料類型統計
            print("\n燃料類型分布:")
            fuel_counts = df['燃料'].value_counts()
            for fuel, count in fuel_counts.head(5).items():
                print(f"  {fuel}: {count:,} 筆 ({count/len(df)*100:.1f}%)")
            
            # 顯示前3筆預覽
            print("\n" + "=" * 70)
            print("資料預覽（前3筆）:")
            print("=" * 70)
            print()
            
            pd.set_option('display.max_columns', None)
            pd.set_option('display.width', None)
            pd.set_option('display.max_colwidth', 30)
            
            preview_df = df.head(3)[['序號', '車輛', '年份', '售價', '燃料', '瀏覽', '頁碼']]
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
                print(f"🚚 資料筆數: {len(df):,} 筆")
                print(f"📋 欄位數量: {len(df.columns)} 個")
                print(f"📄 來源頁數: {df['頁碼'].nunique()} 頁")
                print()
            else:
                print("\n✗ 儲存失敗")
                return 1
        else:
            print("\n✗ 未能取得資料")
            return 1
    
    except KeyboardInterrupt:
        print("\n\n⚠ 使用者中斷程式")
        return 1
    except Exception as e:
        print(f"\n✗ 程式執行失敗: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
