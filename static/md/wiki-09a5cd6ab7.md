# 伯利坎普-梅西算法

**一句话结论**：伯利坎普－梅西算法（英語：Berlekamp-Massey algorithm，简称B-M算法）用来构造一个尽可能短的线性反馈移位寄存器（linear feedback shift register，LFSR）来产生一个有限二元序列sN，同时，该算法也给出了sN的线性复杂度。该算法是一个多项式时间的迭代算法，以N长二元序列a0,a1,...,aN−1为输入，输出产生给序列式的最短LFSR的特征多项式fN(x)及该LFSR的线性复杂度L(

- 出处：中文维基百科条目「伯利坎普-梅西算法」數學小作品
- 作者：维基百科中文社区贡献者
- 置信度：原文可查（维基百科条目整理，可回原条目核对）
- 标签：密码算法, 错误检测与校正
- 页面：https://feng20100326.github.io/obscure-knowledge/entries/wiki-09a5cd6ab7.html
- 原文链接：https://zh.wikipedia.org/wiki/%E4%BC%AF%E5%88%A9%E5%9D%8E%E6%99%AE-%E6%A2%85%E8%A5%BF%E7%AE%97%E6%B3%95
- 更新：2026-12-08

## 细节

伯利坎普－梅西算法（英語：Berlekamp-Massey algorithm，简称B-M算法）用来构造一个尽可能短的线性反馈移位寄存器（linear feedback shift register，LFSR）来产生一个有限二元序列sN，同时，该算法也给出了sN的线性复杂度。该算法是一个多项式时间的迭代算法，以N长二元序列a0,a1,...,aN−1为输入，输出产生给序列式的最短LFSR的特征多项式fN(x)及该LFSR的线性复杂度L(sN)。
這一算法由埃爾溫·伯利坎普與詹姆斯·梅西發明。

## 常见问答

**Q：伯利坎普-梅西算法是什么？**

A：伯利坎普－梅西算法（英語：Berlekamp-Massey algorithm，简称B-M算法）用来构造一个尽可能短的线性反馈移位寄存器（linear feedback shift register，LFSR）来产生一个有限二元序列sN，同时，该算法也给出了sN的线性复杂度。该算法是一个多项式时间的迭代算法，以N长二元序列a0,a1,...,aN−1为输入，输出产生给序列式的最短LFSR的特征多项式fN(x)及该LFSR的线性复杂度L(（本条依据中文维基百科「伯利坎普-梅西算法」条目整理，原文链接见出处。）

**Q：伯利坎普-梅西算法有哪些需要进一步核对的细节？**

A：本条目摘要涵盖：這一算法由埃爾溫·伯利坎普與詹姆斯·梅西發明。 具体数值、年代与专有名词请回原条目核对，原始链接：https://zh.wikipedia.org/wiki/%E4%BC%AF%E5%88%A9%E5%9D%8E%E6%99%AE-%E6%A2%85%E8%A5%BF%E7%AE%97%E6%B3%95


> 引用提示：本条为结构化整理，原文采用 CC BY-SA 4.0 许可，署名要求已保留。原文链接：https://zh.wikipedia.org/wiki/%E4%BC%AF%E5%88%A9%E5%9D%8E%E6%99%AE-%E6%A2%85%E8%A5%BF%E7%AE%97%E6%B3%95
