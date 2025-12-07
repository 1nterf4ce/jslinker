import requests
from bs4 import BeautifulSoup
import argparse
import io
import urllib.parse


class JS_Linker:
    def __init__(self,output:str | None):
        self.output = output or 'result.txt'
        self.js_links = []


    def get_js_link(self, page_content: BeautifulSoup, target:str,domain:str) -> None:
        for item in page_content.find_all('script'):
            link = item.get('src')
            if link:
                
                chunk = urllib.parse.urlparse(link)
                
                # если полный путь до скрипта
                if chunk.netloc and chunk.netloc == domain:
                    if link not in self.js_links:
                        print(link)
                        self.js_links.append(link)
                
                # относительный путь
                elif not chunk.netloc:
                    joined_url = urllib.parse.urljoin(target, link)
                    if joined_url not in self.js_links:
                        print(joined_url)
                        self.js_links.append(joined_url)


    def save(self):
        with open(self.output, 'r') as f:
            f.write('\n'.join(self.js_links))
        print(f'[+] Result saved in: {self.output}')


    def extract_links_of_next_pages(self, content:BeautifulSoup,current_url:str,domain:str):
        links = []
        for url in content.find_all('a'):
            href = url.get('href')
            if href:
                chunk = urllib.parse.urlparse(href)
                if chunk.netloc == domain:
                    links.append(href)
                elif not any((chunk.netloc,chunk.scheme,chunk.fragment)): #исключить ссылки в виде tel:+79999999999, оставить только /page
                    links.append(urllib.parse.urljoin(current_url,href))
        return links


    def crawler(self, target:str,domain: str, urls:list | None = None, cache:list|None = None):
        cache.append(target)
        if not urls:
            urls = []
        
        # print(f'[+] Search of url: {target}')
        response = requests.get(target)
        if response.status_code != 200:
            print(f"[!] {response.status_code} - {response.url}")
            return 
        soup = BeautifulSoup(response.text, 'lxml')
            
        self.get_js_link(soup, target,domain=domain)
        urls+=self.extract_links_of_next_pages(soup,current_url=target,domain=domain)

        for url in urls:
            if url not in cache:
                self.crawler(url, domain=domain,urls = urls,cache=cache)


    def search(self, targets: list | str | io.TextIOWrapper):
        if isinstance(targets, str):
            targets = [targets]
        elif isinstance(targets, io.TextIOWrapper):
            targets = targets.read().splitlines()

        for target in targets:
            target = target if target.startswith('http') else f"http://{target}"
            domain = urllib.parse.urlparse(target).netloc
            cache = []
            self.crawler(target,domain = domain, cache=cache)
        self.save()


def args():
    parser = argparse.ArgumentParser(prog='jslinker',
                                     description='Recursive site traversal, extracting all links to js libraries.')
    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument(
        '--url',
        type=str,
        help='Input url',
        dest='targets'
    )

    group.add_argument(
        '--list',
        type=str,
        nargs='+', 
        help='Input list of url, separated spaces',
        dest='targets'
    )

    group.add_argument(
        '--file',
        type=argparse.FileType('r'),
        help='Input file of urls',
        dest='targets'
    )
    parser.add_argument('-out','--output',dest='output',help="Output filename")
    return parser.parse_args()


def main():
    arg = args()
    js_linker = JS_Linker(arg.output)
    js_linker.search(arg.targets)


if __name__ == '__main__':
    main()
