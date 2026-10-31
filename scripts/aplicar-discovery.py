"""Ajusta a busca (Discovery) do DSpace para o repositório de TCCs da UDF.

Uso: python3 aplicar-discovery.py <caminho/para/config/spring/api/discovery.xml>

1. Adiciona os filtros "Orientador" e "Curso" em todas as listas onde o filtro
   de autor aparece (filtros da busca e facetas da barra lateral).
2. Faz a busca padrão retornar só TCCs (itens), sem misturar escolas e cursos
   nos resultados; eles continuam na aba "Subcomunidades e Coleções".
Pode ser executado várias vezes: não duplica nada.
"""
import re
import sys

MARCA = "<!-- UDF: filtros personalizados -->"

FILTRO_MISTO = ("<value>(search.resourcetype:Item AND latestVersion:true) OR "
                "search.resourcetype:Collection OR search.resourcetype:Community</value>")
FILTRO_ITENS = "<value>search.resourcetype:Item AND latestVersion:true</value><!-- UDF: só itens -->"

BEANS = """
    <bean id="searchFilterAdvisor" class="org.dspace.discovery.configuration.DiscoverySearchFilterFacet">
        <property name="indexFieldName" value="advisor"/>
        <property name="metadataFields">
            <list>
                <value>dc.contributor.advisor</value>
                <value>dc.contributor.coadvisor</value>
            </list>
        </property>
        <property name="facetLimit" value="10"/>
        <property name="sortOrderSidebar" value="COUNT"/>
        <property name="sortOrderFilterPage" value="COUNT"/>
    </bean>

    <bean id="searchFilterCourse" class="org.dspace.discovery.configuration.DiscoverySearchFilterFacet">
        <property name="indexFieldName" value="course"/>
        <property name="metadataFields">
            <list>
                <value>dc.publisher.course</value>
            </list>
        </property>
        <property name="facetLimit" value="20"/>
        <property name="sortOrderSidebar" value="COUNT"/>
        <property name="sortOrderFilterPage" value="VALUE"/>
    </bean>
"""


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    caminho = sys.argv[1]
    with open(caminho, encoding="utf-8") as f:
        xml = f.read()

    original = xml

    # 1) Filtros Orientador e Curso
    if MARCA in xml:
        print("discovery.xml: filtros Orientador e Curso já aplicados.")
    else:
        def adiciona_refs(m):
            indent = m.group(1)
            return (m.group(0)
                    + f'{indent}<ref bean="searchFilterAdvisor"/>'
                    + f'{indent}<ref bean="searchFilterCourse"/>')

        xml, n = re.subn(r'(\n[ \t]*)<ref bean="searchFilterAuthor"\s*/>', adiciona_refs, xml)
        if n == 0:
            sys.exit("discovery.xml: referência a searchFilterAuthor não encontrada; edite manualmente.")

        fim = xml.rfind("</beans>")
        if fim < 0:
            sys.exit("discovery.xml: tag </beans> não encontrada.")
        xml = xml[:fim] + "    " + MARCA + BEANS + "\n" + xml[fim:]
        print(f"discovery.xml: filtros Orientador e Curso adicionados em {n} listas.")

    # 2) Busca padrão só com itens (a regra aparece apenas na defaultConfiguration)
    if FILTRO_ITENS in xml:
        print("discovery.xml: busca padrão já restrita a TCCs.")
    elif xml.count(FILTRO_MISTO) == 1:
        xml = xml.replace(FILTRO_MISTO, FILTRO_ITENS)
        print("discovery.xml: busca padrão restrita a TCCs.")
    else:
        sys.exit("discovery.xml: filtro da busca padrão não encontrado; edite manualmente.")

    if xml != original:
        with open(caminho, "w", encoding="utf-8", newline="\n") as f:
            f.write(xml)


if __name__ == "__main__":
    main()
