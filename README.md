# 12306 余票提醒助手

这个项目用于查询 12306 余票并在发现可用席位时提醒你，然后打开 12306 官方页面由你手动完成登录、提交订单和支付。

为避免违反平台规则，本项目不实现自动登录、验证码处理、绕过排队、自动下单或自动支付。

## 功能

- 查询指定日期、出发站、到达站的余票
- 按车次前缀、指定车次、席别过滤
- 循环监控并在有票时发出终端提示音
- 可选自动打开 12306 官方购票页面
- 车站代码自动从 12306 官方资源缓存到本地

## 环境

- Python 3.10+
- 不需要安装第三方依赖

## 使用

查询余票：

```powershell
python .\run.py query --date 2026-06-10 --from 北京 --to 上海 --seats 二等座,一等座
```

监控余票，每 60 秒检查一次，发现目标席别后打开官方页面：

```powershell
python .\run.py monitor --date 2026-06-10 --from 北京 --to 上海 --seats 二等座 --interval 60 --open-browser
```

只看高铁或动车：

```powershell
python .\run.py query --date 2026-06-10 --from 北京 --to 上海 --prefixes G,D
```

只看指定车次：

```powershell
python .\run.py monitor --date 2026-06-10 --from 北京 --to 上海 --trains G1,G3 --seats 商务座,一等座
```

如果希望安装成模块后使用，也可以运行：

```powershell
python -m pip install -e .
python -m ticket_assistant --help
```

## 参数

- `--date`：乘车日期，格式 `YYYY-MM-DD`
- `--from`：出发站中文名，例如 `北京`
- `--to`：到达站中文名，例如 `上海`
- `--purpose`：乘客类型，默认 `ADULT`
- `--seats`：席别，多个用英文逗号分隔，例如 `二等座,一等座`
- `--trains`：车次白名单，多个用英文逗号分隔，例如 `G1,G3`
- `--prefixes`：车次前缀，多个用英文逗号分隔，例如 `G,D,C`
- `--interval`：监控间隔秒数，最小 30 秒
- `--max-checks`：最多检查次数，默认 `0` 表示一直检查
- `--open-browser`：发现可用车次时打开 12306 官方页面
- `--refresh-stations`：强制刷新车站代码缓存

## 说明

12306 接口可能调整。如果查询失败，可以先打开一次 12306 官网确认网络和服务正常，再重试：

https://www.12306.cn/index/
