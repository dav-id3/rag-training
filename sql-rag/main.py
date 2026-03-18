# 標準ライブラリ
import argparse
import os

# LangChain関連ライブラリ
from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_ollama import OllamaLLM


# SQLAlchemy関連ライブラリ
from sqlalchemy import Column, DateTime, Text, text
from sqlalchemy.orm import declarative_base, Session, sessionmaker


# モデルやDBの定義
model_sql = OllamaLLM(
    model="llama3.2:3b",
    base_url=os.getenv("OLLAMA_URI","http://localhost:11434"),
    temperature=0.1
    )
model_answer = OllamaLLM(
    model="gemma3", 
    base_url=os.getenv("OLLAMA_URI","http://localhost:11434"),
    temperature=0.1
    )
db = SQLDatabase.from_uri(os.getenv("POSTGRES_URI"))


Base = declarative_base()


# ORM用クラス
class ChatHistory(Base):
    __tablename__ = "chat_history"


    create_at = Column(DateTime, primary_key=True, server_default=text("current_timestamp"))
    user_prompt = Column(Text)
    llm_response = Column(Text)


# 会話履歴をchat_historyテーブルに登録
def save_chat_history(result: dict):
    SessionLocal = sessionmaker(bind=db._engine)


    with SessionLocal() as session:
        record = ChatHistory(
            user_prompt=result["query"],
            llm_response=result["result"]
        )
        session.add(record)
        session.commit()
        print("履歴登録完了。")


#  LLMでの質問処理
def query_llm(user_pmt: str):
    print(f"質問を受け付けました: {user_pmt}")


    pmt_sql = ChatPromptTemplate.from_template('''\
    あなたはSQL生成の専門家です。
    以下のテーブル情報を踏まえ、ユーザの質問に回答する為の情報を取得するSQL文を生成する事。
    なお、回答は```sql```といったマークダウンブロックは不要な為、SQL文のみ回答してください。


    テーブル情報: """
    {table_info}
    """


    質問: """
    {user_pmt}
    """
    ''')


    pmt_answer = ChatPromptTemplate.from_template('''\
    質問: """
    {user_pmt}
    """


    SQL文: """
    {sql}
    """


    SQL結果: """
    {result}
    """


    上記を基に自然な日本語で回答してください。
    ''')


    sql_chain = (
        {"table_info": lambda _: db.get_table_info(), "user_pmt": RunnablePassthrough()}
        | pmt_sql
        | model_sql
        | StrOutputParser()
    )


    # RDBに問い合わせるためのSQL生成
    gen_sql = sql_chain.invoke(user_pmt)
    print("生成したSQL文: ",  gen_sql)


    # SQL実行
    sql_result = db.run(gen_sql)
    print("生成SQL文実行結果", sql_result)


    # ユーザの質問とSQL実行結果をあわせてLLMに問い合わせ
    answer_chain = (
        {"user_pmt": RunnablePassthrough(), "sql": lambda _: gen_sql, "result": lambda _: sql_result}
        | pmt_answer
        | model_answer
        | StrOutputParser()
    )


    answer = answer_chain.invoke(user_pmt)
    print("LLMの回答: ", answer)


    return {"query": user_pmt, "result": answer}


def main():
    parser = argparse.ArgumentParser(description="LangChainベースのRAGシステム")
    parser.add_argument("-q", "--query", type=str, help="LLMへ質問文を行う")
    args = parser.parse_args()


    if not args.query:
        print("クエリ文字列が指定されていません。-h でヘルプを表示できます。")
        return


    result = query_llm(args.query)
    save_chat_history(result)


if __name__ == "__main__":
    main()