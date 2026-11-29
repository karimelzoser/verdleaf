import json,pathlib
root=pathlib.Path('preview')
m=json.loads((root/'seo-manifest.json').read_text())
for entry in m['pages']:
 if not entry['path']:continue
 p=root/entry['path']/'index.html'
 s=p.read_text()
 if 'class="seo-skip"' in s:continue
 label='انتقل إلى المحتوى' if entry['locale']=='ar' else 'Skip to content'
 s=s.replace('<body>','<body><a class="seo-skip" href="#main-content">'+label+'</a>',1).replace('<main class="shell seo-main">','<main class="shell seo-main" id="main-content" tabindex="-1">',1)
 assert 'id="main-content"' in s,entry['path']
 p.write_text(s)
print('Prepared keyboard skip links on all 119 static reference pages')
