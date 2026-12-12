# OpenStreetMap's whole planet by SPARQL (QLever, University of Freiburg's public service): seconds where Overpass takes
# hours. q(query) -> TSV text. Relations: ?r osmrel:member ?m . ?m osmrel:member_id ?id; osmrel:member_role ?role;
# osmrel:member_pos ?pos. Geometry: ?id geo:hasGeometry/geo:asWKT ?w (its ids are http://, the members' https://).
import sys, urllib.request, urllib.parse, urllib.error
sys.stdout.reconfigure(encoding='utf-8')
P='''PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX osmkey: <https://www.openstreetmap.org/wiki/Key:>
PREFIX osmrel: <https://www.openstreetmap.org/relation/>
PREFIX osm2rdfmember: <https://osm2rdf.cs.uni-freiburg.de/rdf/member#>
PREFIX osm2rdf: <https://osm2rdf.cs.uni-freiburg.de/rdf#>
PREFIX osm: <https://www.openstreetmap.org/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
'''
def q(s,t=180):
    for u in ('https://qlever.dev/api/osm-planet','https://qlever.cs.uni-freiburg.de/api/osm-planet'):
        try: return urllib.request.urlopen(urllib.request.Request(u,data=urllib.parse.urlencode({'query':P+s}).encode(),headers={'User-Agent':'london-live-map/1.0','Accept':'text/tab-separated-values'}),timeout=t).read().decode()
        except urllib.error.HTTPError as e: print(u,e.code,e.read()[:400])
        except Exception as e: print(u,e)
