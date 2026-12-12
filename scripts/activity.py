"""Build a compact graphic from public profile data. No third-party services."""
from collections import Counter
from datetime import date, timedelta, timezone, datetime
from html import escape
import json, os
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """query {
  user(login:"OsaidZiad04"){
    contributionsCollection {
      contributionCalendar {weeks { contributionDays {date contributionCount} }}
    }
    repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,
                 orderBy:{field:PUSHED_AT,direction:DESC}) {
      totalCount nodes {stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}) {
        edges {size node {name}}}}
    }
  }
}"""

def render(user):
    repos=user['repositories']
    days={date.fromisoformat(d['date']):d['contributionCount']
          for w in user['contributionsCollection']['contributionCalendar']['weeks']
          for d in w['contributionDays']}
    today=datetime.now(timezone.utc).date()
    seq=[days.get(today-timedelta(days=n),0) for n in reversed(range(84))]
    streak=0
    day=today if days.get(today) else today-timedelta(days=1)
    while days.get(day):
        streak+=1
        day-=timedelta(days=1)
    langs=Counter()
    for repo in repos['nodes']:
        for edge in repo['languages']['edges']:
            langs[edge['node']['name']]+=edge['size']
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 342" width="1100" height="342" font-family="Arial,sans-serif" fill="#11192c"><rect width="1100" height="342" fill="#eff3ff" rx="24"/>']
    def label(x,y,s,size=19,color='#384561'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{escape(str(s))}</text>')
    for i,(name,v) in enumerate([('Contributions · 12 weeks',sum(seq)),('Day streak',streak),('Public originals',repos['totalCount']),('Stars',sum(r['stargazerCount'] for r in repos['nodes']))]):
        x=[34,372,631,905][i]
        label(x,44,name,22)
        label(x,106,v,52,'#153fed')
    for i,v in enumerate(seq):
        h=4+104*(v/max(1,max(seq)))**0.63
        svg.append(f'<rect x="{34+12.3*i:.1f}" y="{231-h:.1f}" width="9.5" height="{h:.1f}" rx="3" fill="{"#153fed" if v else "#b4c3e1"}"><animate attributeName="opacity" values="1;.45;1;1" keyTimes="0;.06;.12;1" dur="7s" begin="{i*.055:.2f}s" repeatCount="indefinite"/></rect>')
    label(34,264,'Daily contributions  /  through '+str(today)+' UTC')
    total=sum(langs.values()) or 1
    label(34,312,'Code by bytes    ' + '    ·    '.join(f'{k} {v/total:.0%}' for k,v in langs.most_common(4)),22,'#112657')
    return ''.join(svg)+'</svg>'

if __name__=='__main__':
    req=Request('https://api.github.com/graphql',json.dumps({'query':QUERY}).encode(),
                {'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
    with urlopen(req,timeout=30) as response:
        data=json.load(response)
    if data.get('errors'):
        raise ValueError(data['errors'])
    path=Path('assets/v2/activity.svg')
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(render(data['data']['user']))
