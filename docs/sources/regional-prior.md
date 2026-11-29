# 柳莺识别的地区辅助排序

在首页「鉴定设置」选择录音或照片的采集地区。同一批文件使用同一地区，默认不限地区。请按素材的采集地选，跨地区素材可分批处理。

| 柳莺 | 本版采用的分布线索 | 来源 |
| --- | --- | --- |
| 褐柳莺 *Phylloscopus fuscatus* | 黑龙江、吉林有繁殖记录，广西、广东、海南有越冬记录 | [中科院昆明动物所](https://datacenter.kiz.ac.cn/DataBase/BirdDetail/1134) |
| 橙斑翅柳莺 *Phylloscopus pulcher* | 青海东南、陕西南部、四川西部、藏东南及云南部分地区有繁殖或采集记录 | [中科院昆明动物所](https://datacenter.kiz.ac.cn/DataBase/BirdDetail/1142) |
| 峨眉柳莺 *Phylloscopus emeiensis* | 陕南、四川中部和东南部、滇东北、黔东、粤北部分山地有记录 | [动物学杂志](https://dwxzz.alljournals.cn/dwxb/article/pdf/20120321) |
| 灰岩柳莺 *Phylloscopus calciatilis* | 广西西南部有记录 | [动物学杂志](https://dwxzz.alljournals.cn/dwxb/article/pdf/20120321) |
| 海南柳莺 *Phylloscopus hainanus* | 海南岛有分布 | [动物学杂志](https://dwxzz.alljournals.cn/dwxb/article/pdf/20120321) |
| 极北柳莺 *Phylloscopus borealis* | 台湾有较常见越冬记录 | [台湾鸟类名录](https://www.bird.org.tw/sites/default/files/field/file/download/2023%E5%B9%B4%E8%87%BA%E7%81%A3%E9%B3%A5%E9%A1%9E%E5%90%8D%E9%8C%84%2020240624%E4%BF%AE%E6%AD%A3_0.pdf) |
| 黄腰柳莺 *Phylloscopus proregulus* | 香港越冬，冬末在部分林地较多 | [香港观鸟会](https://avifauna.hkbws.org.hk/species/0320/038100) |
| 黄眉柳莺 *Phylloscopus inornatus* | 香港越冬，云南有记录 | [香港观鸟会](https://avifauna.hkbws.org.hk/species/0320/038100)、[中科院昆明动物所](https://datacenter.kiz.ac.cn/DataBase/BirdDetail/1144) |

参考 [iNaturalist Geomodel](https://github.com/inaturalist/model-files) 和 [BirdNET Geomodel](https://github.com/birdnet-team/geomodel) 的地区先验思路。程序使用上表的离线分布线索。两种已收录柳莺进入前两名、且分数接近时，有对应地区线索的候选可以升到首位。照片分差上限为 0.04，录音为 0.03。保留原始模型分数与调整记录。启用地区后仍须通过原检测、柳莺门控和录音判定阈值。未收录的鸟种保持中性。

资料包含局部与季节性观察，无法据此估算全年、省域各地的出现概率。当前规则属于待独立地点评测的辅助功能。
