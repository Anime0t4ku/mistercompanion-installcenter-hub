"""Generate JSON Schema documents (checked in as static files)."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def write(name,obj):
    (ROOT/'schemas'/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
def obj(props,required=(),extra=False):
    return {'type':'object','properties':props,'required':list(required),'additionalProperties':extra}
def arr(items,minitems=0):return {'type':'array','items':items,'minItems':minitems,'uniqueItems':True}
def enum(*s):return {'enum':list(s)}
def ref(n):return {'$ref':'#/$defs/'+n}
s={'type':'string','minLength':1}
line={'type':'string','pattern':r'^[^\r\n\x00]*$','maxLength':2048}
url={'type':'string','pattern':r'^https://[^\s]+$','format':'uri'}
idp={'type':'string','pattern':'^[a-z0-9_]+$'}
path={'type':'string','pattern':r'^/media/fat/[^\r\n\x00]+$'}
bool_={'type':'boolean'}
section={'type':'string','pattern':r'^[^\[\]\r\n\x00]+$','maxLength':128}
values={'type':'object','minProperties':1,'propertyNames':{'pattern':r'^[A-Za-z0-9_.-]+$'},'additionalProperties':line}
legacy=obj({'section':section,'values':values},['section','values'])
ini=obj({'file':path,'section':section,'values':values,'write':enum('upsert','if_absent'),'required':bool_,
 'apply_on':arr(enum('install','update','repair'),1),'phase':enum('before_install','after_install'),
 'uninstall':enum('remove_matching_keys','remove_matching_section','keep'),'legacy_sections':arr(legacy),'reboot':bool_},
 ['file','section','values','write','required','apply_on','phase','uninstall','legacy_sections','reboot'])
source={'oneOf':[obj({'kind':{'const':'url'},'url':url,'sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'}},['kind','url']),
 obj({'kind':{'const':'github_release'},'repo':{'type':'string','pattern':'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$'},'asset_suffix':line},['kind','repo','asset_suffix'])]}
file=obj({'source':ref('source'),'path':path,'executable':bool_},['source','path','executable'])
db=obj({'id':{'type':'string','pattern':r'^[A-Za-z0-9_.\-/]+$','maxLength':150},'url':url,'presence_url':url,
 'registration':{'const':'existing_or_main'},'filter':{'oneOf':[line,{'type':'null'}]},'scope':{'const':'named_only'},
 'batch':bool_,'shared_with':idp},['id','url','presence_url','registration','filter','scope','batch'])
wall=obj({'database_url':url,'raw_base':url,'target':path,'variants':arr(enum('169','43')),'variant_43_tokens':arr(s)},['database_url','raw_base','target','variants','variant_43_tokens'])
detect=obj({'method':enum('database_markers','file_exists','rom_manifest','wallpaper_inventory','builtin'),
 'marker_selection':enum('legacy_top3_any','explicit'),'require_registration':bool_,'manual_install':enum('migrate_update'),
 'unknown_markers':enum('builtin_fallback','unknown'),'paths':arr(path,1),'match':enum('all','any')},['method'])
update=obj({'method':enum('named_database','script_version','rom_manifest_version','wallpaper_missing','builtin','none','manifest_version'),'enabled':bool_,'source_url':url,'version_path':path,'missing_version':enum('update_available')},['method','enabled'])
uninstall=obj({'method':enum('named_database','tracked_files','rom_manifest','wallpaper_inventory','builtin'),'legacy_filter':{'const':'!all'},'missing_drive_retry':bool_},['method'])
compat=obj({'adapter_id':idp,'source_refs':{'type':'object','additionalProperties':{'type':'string','pattern':r'^core\.[a-z0-9_]+:[A-Za-z0-9_]+$'}},'notes':s,
 'execution_scope':enum('all_operations','fallback_until_parity_verified')},['adapter_id','source_refs','notes','execution_scope'])
archive=obj({'source':ref('source'),'format':enum('zip','tar.gz'),'members':arr(obj({'member':s,'path':path,'executable':bool_},['member','path','executable']),1)},['source','format','members'])
backend=obj({'kind':enum('downloader','script','file','archive','rom','wallpaper_pack','custom'),'execution':enum('declarative','builtin'),
 'legacy_handler':idp,'modes':arr(enum('online','sd_card'),1),'actions':arr(idp,1),'ini':arr(ref('ini')),'requires':arr(s,1),
 'compatibility':ref('compatibility'),'database':ref('database'),'files':arr(ref('file'),1),'archive':archive,'wallpaper':wall,
 'detection':detect,'update':update,'uninstall':uninstall,'result':obj({'install':enum('none','soft_reboot'),'uninstall':enum('none','soft_reboot')},['install','uninstall'])},
 ['kind','execution','modes','actions','ini','requires','detection','update','uninstall'])
backend['allOf']=[
 {'if':{'properties':{'kind':{'const':k}}},'then':{'required':[field]}} for k,field in [('downloader','database'),('script','files'),('file','files'),('archive','archive'),('wallpaper_pack','wallpaper')]]
backend['allOf']+=[{'if':{'properties':{'execution':{'const':'builtin'}}},'then':{'required':['legacy_handler','compatibility']}},{'if':{'properties':{'kind':{'const':'custom'}}},'then':{'properties':{'execution':{'const':'builtin'}}}}]
entry=obj({'schema_version':{'const':2},'id':idp,'category':enum('scripts','cores','extras','roms','wallpaper_packs'),
 'type':enum('script','core','extra','rom','wallpaper_pack'),'handler':idp,'name':s,'author':s,'date_added':s,'description':s,'visibility':enum('public','hidden','template'),'sort_order':{'type':'integer','minimum':0},
 'backend':ref('backend'),'thumbnail':{'type':['string','null']},'resolved_thumbnail':{'type':['string','null']},
 'gallery':{'type':'array'},'project_url':{'oneOf':[url,{'type':'null'}]},'official_url':{'oneOf':[url,{'type':'null'}]},
 'version':{'type':['string','null']},'release_date':{'type':['string','null']},'license_url':{'type':['string','null']},'source_url':{'type':['string','null']},
 'license_name':s,'redistribution_status':s,'redistribution_notes':s,'system':s,'genres':arr(s),'tags':arr(s),
 'default_install_path':s,'allow_custom_install_path':bool_,'download':obj({'url':url,'type':enum('file','archive'),'filename':s,'install_extensions':{'oneOf':[arr(s),s]},'sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'}},['url','type'],True)},
 ['schema_version','id','category','type','handler','name','author','date_added','description','visibility','sort_order','backend'])
entry['allOf']=[{'if':{'properties':{'type':{'const':'rom'}}},'then':{'required':['version','default_install_path','download','redistribution_status']}}]
entry.update({'$schema':'https://json-schema.org/draft/2020-12/schema','$defs':{'ini':ini,'source':source,'file':file,'database':db,'compatibility':compat,'backend':backend},'title':'Install Center entry v2'})
write('entry.schema.json',entry)
category=obj({'id':enum('scripts','cores','extras','roms','wallpaper_packs'),'name':s,'description':s,'sort_order':{'type':'integer'},'hide_when_empty':bool_,'default_thumbnail':s},['id','name','description','sort_order'])
write('categories.schema.json',dict(obj({'schema_version':{'enum':[1,2]},'categories':arr(category,1)},['schema_version','categories']),**{'$schema':'https://json-schema.org/draft/2020-12/schema'}))
write('catalog.schema.json',dict(obj({'schema_version':{'const':2},'catalog_version':s,'name':s,'updated':{'type':'string','format':'date'},'minimum_app_version':s,'categories_file':{'const':'categories.json'},'items':arr({'type':'string','pattern':r'^entries/[a-z_]+/[a-z0-9_]+\.json$'})},['schema_version','catalog_version','name','updated','minimum_app_version','categories_file','items']),**{'$schema':'https://json-schema.org/draft/2020-12/schema'}))
