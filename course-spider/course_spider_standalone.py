#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
教务系统课表爬虫 - 独立版本
与项目中desktop_schedule_app.py的爬虫逻辑完全一致
"""

import os
import json
import time
import re
import urllib.request

try:
    from selenium import webdriver
    from selenium.webdriver.edge.options import Options as EdgeOptions
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    webdriver = None
    EdgeOptions = None
    ChromeOptions = None


def extract_schedule(driver):
    """从浏览器中提取课表数据 - 与项目中desktop_schedule_app.py完全一致"""
    try:
        all_windows = driver.window_handles
        target_window = None
        
        for handle in all_windows:
            driver.switch_to.window(handle)
            if "/course-table" in driver.current_url:
                target_window = handle
                break
        
        if not target_window:
            return None, "请先打开课表页面"
        
        driver.switch_to.window(target_window)
        current_url = driver.current_url
        
        time.sleep(2)
        
        cookies = driver.get_cookies()
        
        cookie_str = ""
        for cookie in cookies:
            if cookie['name'] == 'SESSION':
                cookie_str = f"SESSION={cookie['value']}"
                break
        
        if not cookie_str:
            auth_cookies = []
            for cookie in cookies:
                cookie_name_lower = cookie['name'].lower()
                if any(keyword in cookie_name_lower for keyword in ['session', 'auth', 'ticket', 'vpn', 'token', 'jwt', 'sso', 'user']):
                    auth_cookies.append(f"{cookie['name']}={cookie['value']}")
            if auth_cookies:
                cookie_str = "; ".join(auth_cookies)
        
        if not cookie_str:
            return None, "未找到认证Cookie，请重新登录"
        
        js_code = """
        var result = {lessonIds: [], stdPersonId: ''};
        try { if (window.lessonIds && window.lessonIds.length > 0) { result.lessonIds = window.lessonIds; } } catch(e) {}
        try { if (window.stdPersonId) { result.stdPersonId = window.stdPersonId; } } catch(e) {}
        try { var url = window.location.href; var match = url.match(/stdPersonId=(\\d+)/); if (match) result.stdPersonId = match[1]; } catch(e) {}
        return result;
        """
        
        params = driver.execute_script(js_code)
        lesson_ids = params.get("lessonIds", [])
        std_person_id = params.get("stdPersonId", "")
        
        if not std_person_id:
            page_source = driver.page_source
            patterns = [r"stdPersonId\s*[=:]\s*(\d+)", r"data\[['\"]stdPersonId['\"]\]\s*=\s*(\d+)"]
            for pattern in patterns:
                matches = re.findall(pattern, page_source)
                if matches:
                    std_person_id = matches[0]
                    break
        
        if not lesson_ids or not std_person_id:
            return None, f"无法获取参数: lessonIds={len(lesson_ids)}, stdPersonId={std_person_id}"
        
        is_vpn = 'webvpn' in current_url
        
        if is_vpn:
            api_url = "https://webvpn.cwnu.edu.cn/student/ws/schedule-table/datum"
            origin = "https://webvpn.cwnu.edu.cn"
            referer = current_url
        else:
            api_url = "https://jwxt.cwnu.edu.cn/student/ws/schedule-table/datum"
            origin = "https://jwxt.cwnu.edu.cn"
            referer = "https://jwxt.cwnu.edu.cn/student/for-std/course-table"
        
        headers = {
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Cookie": cookie_str,
            "Origin": origin,
            "Referer": referer,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "X-Requested-With": "XMLHttpRequest"
        }
        
        post_data = {
            "lessonIds": lesson_ids,
            "stdPersonId": int(std_person_id) if std_person_id else 0,
            "studentId": "",
            "weekIndex": ""
        }
        
        data_bytes = json.dumps(post_data).encode("utf-8")
        req = urllib.request.Request(url=api_url, headers=headers, data=data_bytes)
        response = urllib.request.urlopen(req, timeout=30)
        content = response.read().decode('utf-8')
        schedule_data = json.loads(content)
        
        return schedule_data, None
        
    except Exception as e:
        return None, str(e)


def main():
    """主函数"""
    if not SELENIUM_AVAILABLE:
        print("❌ 错误: 请先安装Selenium")
        print("   运行: pip install selenium")
        input("按 Enter 键退出...")
        return
    
    print("=" * 50)
    print("    教务系统课表爬虫 - 独立版本")
    print("=" * 50)
    print()
    print("使用步骤:")
    print("1. 程序将启动浏览器")
    print("2. 在浏览器中登录教务系统")
    print("3. 进入课表页面")
    print("4. 等待课表加载完成后按 Enter 键")
    print("5. 课表数据将保存为 courses.json")
    print()
    
    browser_choice = input("请选择浏览器 (1=Edge, 2=Chrome，默认Edge): ").strip()
    if browser_choice == "2":
        browser = "chrome"
    else:
        browser = "edge"
    
    print(f"\n正在启动 {browser} 浏览器...")
    print("(首次启动可能需要几秒，请耐心等待...)")
    
    try:
        if browser == "edge":
            options = EdgeOptions()
            options.add_argument("--start-maximized")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_experimental_option("detach", True)
            options.page_load_strategy = 'eager'
            print("正在初始化Edge浏览器...")
            driver = webdriver.Edge(options=options)
        else:
            options = ChromeOptions()
            options.add_argument("--start-maximized")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_experimental_option("detach", True)
            options.page_load_strategy = 'eager'
            print("正在初始化Chrome浏览器...")
            driver = webdriver.Chrome(options=options)
        
        print("浏览器已启动，正在打开学校首页...")
        driver.set_page_load_timeout(30)
        driver.get("https://www.cwnu.edu.cn/")
        
        print("\n✅ 浏览器已启动")
        print("请在浏览器中登录教务系统并进入课表页面")
        input("课表加载完成后按 Enter 键继续...")
        
        print("\n正在提取课表数据...")
        schedule_data, error = extract_schedule(driver)
        
        if error:
            print(f"❌ 提取失败: {error}")
            input("按 Enter 键退出...")
            driver.quit()
            return
        
        if not schedule_data:
            print("❌ 未找到课表数据")
            input("按 Enter 键退出...")
            driver.quit()
            return
        
        save_path = os.path.join(os.path.expanduser("~"), "Desktop", "courses.json")
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(schedule_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 成功提取 {len(schedule_data)} 门课程")
        print(f"✅ 数据已保存到: {save_path}")
        
        close_browser = input("\n是否关闭浏览器? (y/n，默认n): ").strip().lower()
        if close_browser == "y":
            driver.quit()
            print("浏览器已关闭")
        
    except Exception as e:
        print(f"❌ 发生错误: {str(e)}")
        input("按 Enter 键退出...")


if __name__ == "__main__":
    main()