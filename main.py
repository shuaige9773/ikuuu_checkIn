import os
import time

import requests

# url = 'https://ikuuu.nl'  # ikuuu 当前官方域名（2026-04-14），以官网最新地址为准
url = os.environ.get('URL')
login_url = '{}/auth/login'.format(url)
check_url = '{}/user/checkin'.format(url)
logout_url = '{}/user/logout'.format(url)

push_endpoint = 'http://www.pushplus.plus/send'


def build_headers(base_url):
    return {
        'origin': base_url,
        'referer': '{}/auth/login'.format(base_url),
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36',
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'x-requested-with': 'XMLHttpRequest',
    }


def push(sckey, content):
    if not sckey:
        return
    try:
        requests.post(
            url=push_endpoint,
            params={'token': sckey, 'title': 'ikuuu签到', 'content': content},
            timeout=15,
        )
        print('推送成功')
    except requests.exceptions.RequestException as e:
        print('推送失败: {}'.format(e))


def checkIn(email, passwd, sckey):
    session = requests.Session()
    session.headers.update(build_headers(url))
    try:
        print('账户【{}】进行登录...'.format(email))
        login_resp = session.post(
            url=login_url,
            data={'email': email, 'passwd': passwd},
            timeout=15,
        )
        login_resp.raise_for_status()
        login_result = login_resp.json()
        login_msg = login_result.get('msg', '')
        print(login_msg)
        if login_result.get('ret') != 1:
            content = '登录失败: {}'.format(login_msg or '未知错误')
            push(sckey, content)
            return

        check_resp = session.post(url=check_url, timeout=15)
        check_resp.raise_for_status()
        check_result = check_resp.json()
        content = check_result.get('msg', '签到完成')
        print(content)
        push(sckey, content)
    except requests.exceptions.Timeout:
        content = '签到失败: 请求超时'
        print(content)
        push(sckey, content)
    except requests.exceptions.ConnectionError as e:
        content = '签到失败: 网络连接错误 ({})'.format(e)
        print(content)
        push(sckey, content)
    except ValueError:
        content = '签到失败: 响应不是合法 JSON，可能域名失效或被重定向到登录页'
        print(content)
        push(sckey, content)
    except requests.exceptions.RequestException as e:
        content = '签到失败: {}'.format(e)
        print(content)
        push(sckey, content)
    finally:
        try:
            session.get(logout_url, timeout=10)
        except requests.exceptions.RequestException:
            pass
        session.close()


if __name__ == '__main__':
    info = os.environ.get('INFO', '')
    for user in info.split(','):
        if not user.strip():
            continue
        user_split = user.split('<split>')
        email = user_split[0]
        password = user_split[1]
        sckey = user_split[2] if len(user_split) > 2 else ''
        checkIn(email, password, sckey)
        time.sleep(2)
