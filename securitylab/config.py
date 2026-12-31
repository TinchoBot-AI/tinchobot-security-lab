"""Explicit scope and bounded, read-only test contracts."""
import ipaddress
import re
from urllib.parse import unquote, urlsplit

MAX_BODY = 262144
RISKY = re.compile(r"(?:^|/)(?:logout|signout|delete|remove|destroy|archive|unsubscribe|send|pay|checkout|reset)(?:/|$)", re.I)


class ConfigError(ValueError):
    pass


def path_ok(path, *, query=False):
    if not isinstance(path, str) or len(path) > 1024:
        return False
    decoded = path
    for _ in range(3):
        decoded = unquote(decoded)
    u = urlsplit(decoded)
    return (path.startswith('/') and not path.startswith('//') and not u.scheme and not u.netloc
            and not u.fragment and (query or not u.query) and '\\' not in decoded
            and not any(ord(c) < 33 for c in decoded) and '..' not in u.path.split('/')
            and not RISKY.search(u.path))


def normalize(config):
    if not isinstance(config, dict):
        raise ConfigError('La configuración debe ser un objeto JSON.')
    if config.get('authorized') is not True:
        raise ConfigError('Confirmá que tenés autorización para revisar este destino.')
    raw = config.get('target', '')
    if not isinstance(raw, str) or len(raw) > 1024:
        raise ConfigError('Destino inválido.')
    u = urlsplit(raw)
    if (u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password
            or u.query or u.fragment or any(ord(x) < 33 for x in raw) or '\\' in raw):
        raise ConfigError('Usá una URL http/https sin credenciales, parámetros ni fragmentos.')
    try:
        host = u.hostname.encode('idna').decode('ascii').lower()
        port = u.port or (443 if u.scheme == 'https' else 80)
    except (ValueError, UnicodeError) as e:
        raise ConfigError('Host o puerto inválido.') from e
    if not 1 <= port <= 65535:
        raise ConfigError('Puerto inválido.')
    display_host = '['+host+']' if ':' in host else host
    origin = u.scheme+'://'+display_host+((':'+str(port)) if port != (443 if u.scheme == 'https' else 80) else '')
    base = u.path or '/'
    if not path_ok(base):
        raise ConfigError('Ruta inicial fuera del alcance permitido.')
    prefixes = config.get('path_prefixes', [base.rsplit('/',1)[0]+'/' if not base.endswith('/') else base])
    if not isinstance(prefixes, list) or not prefixes or len(prefixes) > 12 or not all(path_ok(p) for p in prefixes):
        raise ConfigError('Prefijos de rutas inválidos.')
    paths = config.get('paths', [base])
    if not isinstance(paths,list) or len(paths)>30 or not paths or not all(path_ok(p) for p in paths):
        raise ConfigError('Configurá entre 1 y 30 rutas de lectura explícitas.')
    private = config.get('allow_private_hosts', [])
    if not isinstance(private,list) or len(private)>5 or any(not isinstance(x,str) or x.lower()!=host for x in private):
        raise ConfigError('El permiso privado, si hace falta, debe nombrar solo el host exacto del destino.')
    limits={}
    for name,default,low,high in [('max_requests',30,1,100),('max_pages',12,1,30),('timeout_seconds',8,1,15),('max_seconds',120,5,300)]:
        value=config.get(name,default)
        if type(value) is not int or not low<=value<=high:
            raise ConfigError('Límite inválido: '+name)
        limits[name]=value
    identities=config.get('identities',{})
    if not isinstance(identities,dict) or len(identities)>4:
        raise ConfigError('Máximo cuatro identidades de prueba.')
    for name,env in identities.items():
        if not isinstance(name,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,32}',name) or not isinstance(env,str) or not re.fullmatch(r'TSL_IDENTITY_[A-Z0-9_]{1,60}',env):
            raise ConfigError('Las identidades referencian variables TSL_IDENTITY_*, nunca tokens en el JSON.')
    checks=config.get('api_checks',[])
    if not isinstance(checks,list) or len(checks)>20:
        raise ConfigError('Máximo veinte contratos API de solo lectura.')
    normalized_checks=[]
    for c in checks:
        if isinstance(c,dict) and c.get('method','GET')!='GET':
            raise ConfigError('Los contratos API solo admiten GET.')
        if not isinstance(c,dict) or not path_ok(c.get('path',''),query=True):
            raise ConfigError('Ruta de contrato API inválida.')
        identity=c.get('identity','anonymous')
        if identity!='anonymous' and identity not in identities:
            raise ConfigError('Identidad no configurada.')
        expectation=c.get('expect','deny')
        if expectation not in ('deny','ok','masked'):
            raise ConfigError('Expectativas API: deny, ok o masked.')
        field=c.get('json_path','')
        if not isinstance(field,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{0,100}',field):
            raise ConfigError('Ruta JSON inválida.')
        normalized_checks.append({'name':str(c.get('name','Contrato API'))[:80],'path':c['path'],'identity':identity,'expect':expectation,'json_path':field})
    out={'name':str(config.get('name','Mi aplicación'))[:100], 'target':origin+base,'origin':origin,'host':host,'port':port,
         'scheme':u.scheme,'authorized':True,'paths':paths,'path_prefixes':prefixes,'crawl':config.get('crawl',False) is True,
         'allow_private_hosts':private,'identities':identities,'api_checks':normalized_checks,**limits}
    for p in paths+[c['path'] for c in normalized_checks]:
        if not in_scope(out,p):
            raise ConfigError('Ruta fuera de los prefijos autorizados.')
    return out


def in_scope(config,path):
    if not path_ok(path,query=True):return False
    p=urlsplit(unquote(path)).path
    return any(p==prefix.rstrip('/') or p.startswith(prefix if prefix.endswith('/') else prefix+'/') for prefix in config['path_prefixes'])


def address_allowed(address, host, config):
    ip=ipaddress.ip_address(address)
    if isinstance(ip,ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip=ip.ipv4_mapped
    if str(ip)=='fd00:ec2::254':return False
    if ip.is_loopback and host in config['allow_private_hosts']:
        return True
    # Metadata/link-local, multicast, unspecified and reserved addresses stay
    # blocked even when a private development hostname is explicitly allowed.
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved:
        return False
    return ip.is_global or (host in config['allow_private_hosts'] and (ip.is_private or ip.is_loopback))
