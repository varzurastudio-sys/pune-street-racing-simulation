import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc, pyarrow.parquet as pq, os,sys
px=os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
kw=dict(anonymous=True,region='us-west-2')
if px: kw['proxy_options']=px
ca='/root/.ccr/ca-bundle.crt'
import pyarrow as pa
f=fs.S3FileSystem(tls_ca_file_path=ca,**kw) if 'tls_ca_file_path' in (fs.S3FileSystem.__init__.__doc__ or '')+str(fs.S3FileSystem.__doc__) else fs.S3FileSystem(**kw)
W,S,E,N=73.895,18.555,73.935,18.582
b=pc.field('bbox')
flt=(pc.field('bbox','xmin')<E)&(pc.field('bbox','xmax')>W)&(pc.field('bbox','ymin')<N)&(pc.field('bbox','ymax')>S)
for th,ty in [('transportation','segment'),('buildings','building'),('places','place'),('base','land_use'),('base','infrastructure'),('base','land')]:
    d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={th}/type={ty}/',filesystem=f,format='parquet')
    t=d.to_table(filter=flt); pq.write_table(t,f'data/{ty}.parquet'); print(ty,t.num_rows,t.column_names,flush=True)
