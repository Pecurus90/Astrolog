"""Risposte vere di Sesame del CDS, registrate il 3/12/2026 (cds.unistra.fr, rimandato al mirror
del CfA), e un fetch finto: le usano i test del client, della domanda online e della scheda."""

# Sh2-129, che il catalogo ha: per sigla scritta `Sh2-129`, per cono scritta `SH 2-129`.
REAL_SH2_129 = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:noNamespaceSchemaLocation="https://vizier.cds.unistra.fr/xml/sesame_4x.xsd">
<Target option="SNV">
  <name>Sh2-129</name>
  <!-- Q1155731 #1 -->
  <Resolver name="Sca=Simbad (CfA, via client/server)"><!--delay: 50ms [2] -->
    <oid>198302</oid>
    <otype>HII</otype>
    <jpos>21:11:48.00 +59:57:00.0</jpos>
    <jradeg>317.95</jradeg>
    <jdedeg>59.95</jdedeg>
    <refPos>1976A&amp;AS...25...25D</refPos>
    <oname>SH  2-129</oname>
    <nrefs>31</nrefs>
  </Resolver>
</Target>
</Sesame>
<!--- ====Done (2026-Dec-03,07:52:51z)==== -->
"""

# Un nome che nessuno conosce.
REAL_NOTHING = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:noNamespaceSchemaLocation="https://vizier.cds.unistra.fr/xml/sesame_4x.xsd">
<Target option="SNV">
  <name>Nessun Oggetto Cosi</name>
  <!-- Q1155733 #1 -->
  <INFO> *** NNNothing found *** </INFO>
</Target>
</Sesame>
<!--- ====Done (2026-Dec-03,07:52:53z)==== -->
"""

# M31 dalla cache del CDS: `<INFO>` dentro il Resolver.
REAL_M31_CACHED = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:noNamespaceSchemaLocation="https://vizier.cds.unistra.fr/xml/sesame_4x.xsd">
<Target option="SNV">
  <name>M31</name>
  <!-- Q1155737 #1 -->
  <Resolver name="Sca=Simbad (CfA, via client/server)"><!--delay: 0ms [0] -->
    <INFO>from cache</INFO>
    <oid>1575544</oid>
    <otype>AGN</otype>
    <jpos>00:42:44.32 +41:16:07.5</jpos>
    <jradeg>10.68470833</jradeg>
    <jdedeg>41.26875</jdedeg>
    <refPos>2006AJ....131.1163S</refPos>
    <Vel><v>-300.0</v><e>4.0</e><q>C</q><r>2012AJ....144....4M</r></Vel>
    <MType>SA(s)b</MType>
    <oname>M  31</oname>
    <nrefs>13836</nrefs>
  </Resolver>
</Target>
</Sesame>
"""

# UGC 12158: una galassia che Sesame conosce e il catalogo dell'app no.
REAL_UGC_12158 = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:noNamespaceSchemaLocation="https://vizier.cds.unistra.fr/xml/sesame_4x.xsd">
<Target option="SNV">
  <name>UGC 12158</name>
  <!-- Q1163559 #1 -->
  <Resolver name="Sca=Simbad (CfA, via client/server)"><!--delay: 157ms [2] -->
    <oid>1471571</oid>
    <otype>GiG</otype>
    <jpos>22:42:10.52 +19:59:48.8</jpos>
    <jradeg>340.54386908</jradeg>
    <jdedeg>19.99691312</jdedeg>
    <refPos>2020yCat.1350....0G</refPos>
    <errRAmas>3.0615</errRAmas><errDEmas>2.9577</errDEmas>
    <Vel><v>9295</v><e>4</e><q>C</q><r>2022ApJS..261...21Y</r></Vel>
    <MType>Sa-Sc</MType>
    <oname>Z 452-45</oname>
    <nrefs>61</nrefs>
  </Resolver>
</Target>
</Sesame>
<!--- ====Done (2026-Dec-03,08:57:20z)==== -->
"""

# PGC 2557: Sesame lo porta a M 31, che il catalogo ha.
REAL_PGC_2557 = """<?xml version="1.0" encoding="UTF-8"?>
<Sesame xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xsi:noNamespaceSchemaLocation="https://vizier.cds.unistra.fr/xml/sesame_4x.xsd">
<Target option="SNV">
  <name>PGC 2557</name>
  <!-- Q1163563 #1 -->
  <Resolver name="Sca=Simbad (CfA, via client/server)"><!--delay: 320ms [2] -->
    <oid>1575544</oid>
    <otype>AGN</otype>
    <jpos>00:42:44.32 +41:16:07.5</jpos>
    <jradeg>10.68470833</jradeg>
    <jdedeg>41.26875</jdedeg>
    <refPos>2006AJ....131.1163S</refPos>
    <Vel><v>-300.0</v><e>4.0</e><q>C</q><r>2012AJ....144....4M</r></Vel>
    <MType>SA(s)b</MType>
    <oname>M  31</oname>
    <nrefs>13836</nrefs>
  </Resolver>
</Target>
</Sesame>
<!--- ====Done (2026-Dec-03,08:57:22z)==== -->
"""


def asks(answer):
    """Un fetch finto che ricorda gli URL e risponde `answer`, o la alza se e' un'eccezione."""
    calls = []

    def fetch(url):
        calls.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer

    fetch.calls = calls  # type: ignore[attr-defined]
    return fetch
