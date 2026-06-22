import argparse
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

DATA_PATH = os.path.join(os.path.dirname(__file__), 'output', 'data.json')

PURPOSES = [
    "单程车票/机票",
    "住宿",
    "吃",
    "纪念品",
    "市内交通",
    "其他",
]


def load_data():
    if not os.path.exists(DATA_PATH):
        return {"projects": []}
    with open(DATA_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_data(data):
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def find_project(data, project_id_or_name):
    for p in data['projects']:
        if str(p.get('id')) == str(project_id_or_name) or p.get('name') == project_id_or_name:
            return p
    return None


def cmd_init(args):
    data = {"projects": []}
    save_data(data)
    print('初始化完成，已创建 output/data.json')


def cmd_create_project(args):
    data = load_data()
    pid = max([p.get('id', 0) for p in data['projects']] + [0]) + 1
    participants = [x.strip() for x in args.participants.split(',') if x.strip()]
    project = {
        'id': pid,
        'name': args.name,
        'date': args.date,
        'place': args.place,
        'participants': participants,
        'expenses': []
    }
    data['projects'].append(project)
    save_data(data)
    print(f'创建项目 {project["name"]} (id={pid})')


def cmd_list_projects(args):
    data = load_data()
    if not data['projects']:
        print('无项目')
        return
    for p in data['projects']:
        print(f"id={p['id']} 名称={p['name']} 日期={p.get('date','')} 地点={p.get('place','')} 同行={','.join(p.get('participants',[]))}")


def cmd_add_expense(args):
    data = load_data()
    project = find_project(data, args.project)
    if not project:
        print('找不到项目：', args.project)
        return
    if args.purpose not in PURPOSES:
        print('用途必须是下列之一：')
        for p in PURPOSES:
            print(' -', p)
        return
    eid = max([e.get('id', 0) for e in project['expenses']] + [0]) + 1
    amount = float(args.amount)
    expense = {
        'id': eid,
        'purpose': args.purpose,
        'amount': amount,
        'payer': args.payer,
        'note': args.note
    }
    project['expenses'].append(expense)
    save_data(data)
    print(f'在项目 {project["name"]} 中添加支出 id={eid} {amount} 元，付款人：{args.payer}')


def format_money(x):
    d = Decimal(x).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return format(d, 'f')


def compute_settlements(project):
    participants = project.get('participants', [])
    if not participants:
        return [], '项目没有参与人'
    paid = {p: 0.0 for p in participants}
    total = 0.0
    for e in project.get('expenses', []):
        amt = float(e['amount'])
        payer = e['payer']
        if payer not in paid:
            return [], f'付款人 {payer} 不在项目参与人中'
        paid[payer] += amt
        total += amt
    share = total / len(participants) if participants else 0
    balance = {p: round(paid[p] - share, 2) for p in participants}

    creditors = []
    debtors = []
    for p, b in balance.items():
        if b > 0:
            creditors.append([p, b])
        elif b < 0:
            debtors.append([p, -b])
    creditors.sort(key=lambda x: x[1], reverse=False)
    debtors.sort(key=lambda x: x[1], reverse=False)

    settlements = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor, d_amt = debtors[i]
        creditor, c_amt = creditors[j]
        pay = round(min(d_amt, c_amt), 2)
        settlements.append((debtor, creditor, pay))
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if abs(debtors[i][1]) < 0.01:
            i += 1
        if abs(creditors[j][1]) < 0.01:
            j += 1

    return settlements, balance


def cmd_show_project(args):
    data = load_data()
    project = find_project(data, args.project)
    if not project:
        print('找不到项目：', args.project)
        return
    print(f"项目: {project['name']} (id={project['id']})")
    print('日期:', project.get('date',''))
    print('地点:', project.get('place',''))
    print('参与人:', ','.join(project.get('participants',[])))
    print('\n支出明细:')
    for e in project.get('expenses', []):
        print(f"  id={e['id']} 用途={e['purpose']} 金额={format_money(e['amount'])} 付款人={e['payer']} 备注={e.get('note','')}")
    settlements, balance = compute_settlements(project)
    if isinstance(balance, str):
        print('计算错误:', balance)
        return
    print('\n每人净额(正=应收, 负=应付):')
    for p, b in balance.items():
        print(f"  {p}: {format_money(b)}")
    if settlements:
        print('\n结算建议:')
        for d, c, amt in settlements:
            print(f"  {d} -> {c}: {format_money(amt)} 元")
    else:
        print('\n无需结算')


def main():
    parser = argparse.ArgumentParser(description='AA 记账命令行工具')
    sub = parser.add_subparsers()

    p = sub.add_parser('init', help='初始化数据文件')
    p.set_defaults(func=cmd_init)

    p = sub.add_parser('create-project', help='创建旅游项目')
    p.add_argument('--name', required=True)
    p.add_argument('--date', default='')
    p.add_argument('--place', default='')
    p.add_argument('--participants', required=True, help='以逗号分隔的参与人列表')
    p.set_defaults(func=cmd_create_project)

    p = sub.add_parser('list-projects', help='列出项目')
    p.set_defaults(func=cmd_list_projects)

    p = sub.add_parser('add-expense', help='在项目中添加支出')
    p.add_argument('--project', required=True, help='项目 id 或 名称')
    p.add_argument('--purpose', required=True)
    p.add_argument('--amount', required=True)
    p.add_argument('--payer', required=True)
    p.add_argument('--note', default='')
    p.set_defaults(func=cmd_add_expense)

    p = sub.add_parser('show-project', help='显示项目详情并计算AA')
    p.add_argument('--project', required=True)
    p.set_defaults(func=cmd_show_project)

    args = parser.parse_args()
    if not hasattr(args, 'func'):
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == '__main__':
    main()
