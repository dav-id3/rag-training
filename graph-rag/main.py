# 標準ライブラリ
import argparse


# LangChain関連ライブラリ
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langchain_ollama import OllamaLLM
from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
import os

# 以下処理
load_dotenv()
graphdb = Neo4jGraph()


model = OllamaLLM(model="gemma2:2b", base_url= os.getenv("OLLAMA_URI","http://localhost:11434"), temperature=0.1 )
# model = OllamaLLM(model="gemma2:2b", base_url="http://localhost:11434", temperature=0.1 )


def create_index():
    print("ドキュメントを読み込んでDBに登録します。")


    # ローカルディレクトリに配置したファイルの一覧取得
    ldr = DirectoryLoader(
        "./local_documents",  # 登録するドキュメントを配置するローカルディレクトリパス
        glob="*.pdf",
        loader_cls=PyPDFLoader
        )


    #ドキュメントの読み込みを実施
    raw_docs = ldr.load()
    print(len(raw_docs))


    # 読み込んだドキュメントをチャンクに分割
    txt_sp = RecursiveCharacterTextSplitter(chunk_size=250, chunk_overlap=24)
    docs = txt_sp.split_documents(raw_docs)


    # 文字情報からグラフ情報へのコンバート
    llm_graph_transformer = LLMGraphTransformer(llm=model)
    graph_docs = llm_graph_transformer.convert_to_graph_documents(docs)


    # GraphDBに登録(indexing)
    graphdb.add_graph_documents(graph_docs, baseEntityLabel=True ,include_source=True)
    print("インデキシングが完了しました。")


def del_index():
    print("データベースをクリアします。")
    graphdb.query("MATCH (n) DETACH DELETE n")
    print("データベースのクリアが完了しました。")


# def query_llm ( user_pmt: str):
#     print(f"質問を受け付けました: {user_pmt}")
#     chain = GraphCypherQAChain.from_llm(graph=graphdb, llm=model, verbose=True,allow_dangerous_requests=True )
#     ai_msg = chain.invoke(user_pmt)
#     print(f"LLMの応答: {ai_msg}")

def query_llm ( user_pmt: str):
    print(f"質問を受け付けました: {user_pmt}")
    graph_data = graphdb.query("match (x)-[r]->(y) return x, r, y")


    pmt_all = ChatPromptTemplate.from_template('''\
    以下のグラフ構造のみを踏まえて質問に回答してください。


    グラフ構造: """
    {context}
    """


    質問: """
    {user_pmt}
    """
    ''')


    chain = (
        { "context": lambda _: graph_data , "user_pmt": RunnablePassthrough() }
        | pmt_all
        | model
        | StrOutputParser()
    )


    ai_msg = chain.invoke(user_pmt)
    print(f"LLMの応答: {ai_msg}")

def main():
    parser = argparse.ArgumentParser(description="LangChainベースのRAGシステム")
    parser.add_argument("-a", "--add", action="store_true", help="ドキュメント登録・インデックス作成")
    parser.add_argument("-d", "--delete", action="store_true", help="データベースクリア")
    parser.add_argument("-q", "--query", type=str, help="LLMへ質問文を行う")
    args = parser.parse_args()


    if args.add:
        create_index()
    elif args.delete:
        del_index()
    elif args.query:
        query_llm(args.query)
    else:
        print("いずれかのオプションを指定してください。-h オプションで使用方法を確認できます。")


if __name__ == "__main__":
    main()