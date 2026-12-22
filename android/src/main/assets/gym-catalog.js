'use strict';
// Stable catalog IDs grouped by required equipment. An empty list of requirements means no special equipment.
window.LaiyingdeEquipment = {
  groups: {
    自由重量: { db: '哑铃', bb: '杠铃套装', plate: '杠铃片', ez: '曲杆', kb: '壶铃', trap: '六角杠', safety: '安全深蹲杠', landmine: '地雷管' },
    训练架与凳: { bench: '平板凳', incline: '可调上斜凳', decline: '下斜凳', rack: '深蹲/卧推架', smith: '史密斯机', preacher: '牧师凳', pull: '单杠', dip: '双杠', captain: '举腿架', roman: '罗马椅', box: '跳箱/踏板' },
    绳索与上肢器械: { cable: '龙门架/绳索站', pulldown: '高位下拉机', lowrow: '坐姿绳索划船机', row: '胸托划船机', highrow: '高位划船机', tbar: 'T杠划船机', press: '坐姿平推机', lyingpress: '仰卧推胸机', upperpress: '上斜推胸机', lowerpress: '下斜推胸机', fly: '蝴蝶机', reverse: '反向飞鸟机', assisted: '引体/双杠助力机', shoulder: '推肩机', lateral: '侧平举机', curl: '二头弯举机', extension: '三头伸展机', dips: '坐姿臂屈伸机', pullover: '直臂下拉机', shrug: '耸肩机' },
    腿臀与核心器械: { legpress: '倒蹬机', seatedpress: '坐姿腿举机', hack: '哈克深蹲机', quad: '腿屈伸机', seatedcurl: '坐姿腿弯举机', lyingcurl: '俯卧腿弯举机', kneelcurl: '跪姿腿弯举机', hip: '臀推机', adduct: '髋内收机', abduct: '髋外展机', kickback: '跪姿后踢腿机', calf: '站姿提踵机', seatcalf: '坐姿提踵机', donkey: '驴式提踵机', belt: '腰带深蹲机', pendulum: '钟摆深蹲机 / V字深蹲机', sissy: '西斯深蹲架', hinge: '罗马尼亚硬拉机', ghd: '臀腿训练器', crunch: '卷腹机', twist: '转体机', back: '背伸机' },
    小器械与功能训练: { band: '弹力带', wheel: '健腹轮', ball: '健身球', med: '药球', trx: '悬挂带', rings: '吊环', roller: '泡沫轴', massage: '筋膜球', stick: '训练棍', slide: '滑盘', wrist: '卷腕器', weight: '负重腰带', nordic: '北欧挺固定器', towel: '毛巾', bag: '背包', rope: '跳绳', battle: '战绳', climb: '攀爬绳', sled: '雪橇', sand: '沙袋', tire: '轮胎', hammer: '大锤', ladder: '敏捷梯', wallbars: '肋木架', hurdle: '小栏架' },
    有氧与场地: { treadmill: '跑步机', bike: '健身单车', bicycle: '自行车', air: '风阻单车', rower: '划船机', elliptical: '椭圆机', climber: '垂直攀爬机', stairs: '爬楼机', arc: '弧线滑步机', ski: '滑雪机', pool: '泳池' },
  },
  // Each alternative is a complete set of equipment permitted by the catalog instructions.
  alternatives: {
    'lyd_1064': ['treadmill'],
    'lyd_1056': ['treadmill'],
    'lyd_0001': ['box'],
    'lyd_0014': ['box'],
    'lyd_0360': ['box'],
    'lyd_0420': ['box'],
    'lyd_0050': ['plate'],
    'lyd_0114': ['smith'],
    'lyd_0460': ['bench'],
    'lyd_0574': ['bb rack bench'],
    'lyd_0605': ['db box'],
    'lyd_0625': ['bench'],
    'lyd_0827': ['kb box'],
    'lyd_0528': ['db bench plate'],
    'lyd_0478': ['smith plate'],
    'lyd_0540': ['bb plate'],
    'lyd_0799': ['db', 'med'],
    'lyd_0374': ['plate', 'db'],
    'lyd_0383': ['plate', 'db', 'med'],
    'lyd_0422': ['plate', 'db', 'kb'],
    'lyd_0375': ['decline plate', 'decline db'],
    'lyd_0362': ['decline plate', 'decline db'],
    'lyd_0391': ['decline plate', 'decline db'],
  },
  exercises: {
    '': [
      'lyd_1064', 'lyd_1056', 'lyd_0590',
      'lyd_0374',
      'lyd_0022', 'lyd_0023', 'lyd_0024', 'lyd_0025',
      'lyd_0026', 'lyd_0028', 'lyd_0032', 'lyd_0053',
      'lyd_0054', 'lyd_0055', 'lyd_0056', 'lyd_0064',
      'lyd_0073', 'lyd_0076', 'lyd_0077', 'lyd_0086',
      'lyd_0178', 'lyd_0199', 'lyd_0233', 'lyd_0234',
      'lyd_0265', 'lyd_0293', 'lyd_0337', 'lyd_0351',
      'lyd_0357', 'lyd_0358', 'lyd_0359', 'lyd_0364',
      'lyd_0368', 'lyd_0369', 'lyd_0370', 'lyd_0371',
      'lyd_0372', 'lyd_0373', 'lyd_0377', 'lyd_0378',
      'lyd_0382', 'lyd_0383', 'lyd_0386', 'lyd_0387',
      'lyd_0397', 'lyd_0398', 'lyd_0399', 'lyd_0401',
      'lyd_0402', 'lyd_0409', 'lyd_0410', 'lyd_0411',
      'lyd_0419', 'lyd_0421', 'lyd_0422', 'lyd_0426',
      'lyd_0427', 'lyd_0437', 'lyd_0438', 'lyd_0439',
      'lyd_0445', 'lyd_0448', 'lyd_0451', 'lyd_0463',
      'lyd_0464', 'lyd_0465', 'lyd_0469', 'lyd_0470',
      'lyd_0471', 'lyd_0473', 'lyd_0523', 'lyd_0524',
      'lyd_0544', 'lyd_0546', 'lyd_0547', 'lyd_0551',
      'lyd_0554', 'lyd_0555', 'lyd_0585', 'lyd_0586',
      'lyd_0587', 'lyd_0588', 'lyd_0593', 'lyd_0598',
      'lyd_0610', 'lyd_0612', 'lyd_0615', 'lyd_0617',
      'lyd_0618', 'lyd_0619', 'lyd_0620', 'lyd_0621',
      'lyd_0622', 'lyd_0623', 'lyd_0624', 'lyd_0626',
      'lyd_0629', 'lyd_0630', 'lyd_0631', 'lyd_0632',
      'lyd_0634', 'lyd_0635', 'lyd_0638', 'lyd_0640',
      'lyd_0641', 'lyd_0643', 'lyd_0645', 'lyd_0646',
      'lyd_0647', 'lyd_0703', 'lyd_0735', 'lyd_0770',
      'lyd_0771', 'lyd_0774', 'lyd_0782', 'lyd_0783',
      'lyd_0784', 'lyd_0796', 'lyd_0801', 'lyd_0804',
      'lyd_0810', 'lyd_0811', 'lyd_0812', 'lyd_0880',
      'lyd_0886', 'lyd_0887', 'lyd_0891', 'lyd_0892',
      'lyd_0898', 'lyd_0899', 'lyd_0901', 'lyd_0903',
      'lyd_0904', 'lyd_0906', 'lyd_0907', 'lyd_0908',
      'lyd_0909', 'lyd_0913', 'lyd_0914', 'lyd_0915',
      'lyd_0916', 'lyd_0917', 'lyd_0918', 'lyd_0919',
      'lyd_0920', 'lyd_0921', 'lyd_0922', 'lyd_0924',
      'lyd_0927', 'lyd_0928', 'lyd_0929', 'lyd_0930',
      'lyd_0931', 'lyd_0934', 'lyd_0935', 'lyd_0936',
      'lyd_0937', 'lyd_0938', 'lyd_0939', 'lyd_0940',
      'lyd_0941', 'lyd_0942', 'lyd_0944', 'lyd_0945',
      'lyd_0947', 'lyd_0948', 'lyd_0949', 'lyd_0950',
      'lyd_0951', 'lyd_0952', 'lyd_0953', 'lyd_0954',
      'lyd_0955', 'lyd_0956', 'lyd_0957', 'lyd_0958',
      'lyd_0959', 'lyd_0960', 'lyd_0961', 'lyd_0962',
      'lyd_0963', 'lyd_0964', 'lyd_0965', 'lyd_0966',
      'lyd_0967', 'lyd_0968', 'lyd_0969', 'lyd_0970',
      'lyd_0971', 'lyd_0973', 'lyd_0974', 'lyd_0975',
      'lyd_0977', 'lyd_0978', 'lyd_0979', 'lyd_0981',
      'lyd_0982', 'lyd_0983', 'lyd_0985', 'lyd_0986',
      'lyd_0987', 'lyd_0989', 'lyd_0990', 'lyd_0991',
      'lyd_0993', 'lyd_0996', 'lyd_0997', 'lyd_0998',
      'lyd_0999', 'lyd_1000', 'lyd_1001', 'lyd_1002',
      'lyd_1003', 'lyd_1004', 'lyd_1005', 'lyd_1006',
      'lyd_1014', 'lyd_1015', 'lyd_1017', 'lyd_1018',
      'lyd_1019', 'lyd_1020', 'lyd_1021', 'lyd_1022',
      'lyd_1023', 'lyd_1024', 'lyd_1025', 'lyd_1026',
      'lyd_1027', 'lyd_1028', 'lyd_1029', 'lyd_1030',
      'lyd_1032', 'lyd_1037', 'lyd_1041', 'lyd_1044',
      'lyd_1050', 'lyd_1053', 'lyd_1059', 'lyd_1060',
      'lyd_1065', 'lyd_1072',
    ],
    'abduct': [
      'lyd_0532',
    ],
    'adduct': [
      'lyd_0531',
    ],
    'air': [
      'lyd_1066',
    ],
    'arc': [
      'lyd_1040',
    ],
    'assisted': [
      'lyd_0045', 'lyd_0126',
    ],
    'back': [
      'lyd_0132',
    ],
    'bag': [
      'lyd_0697', 'lyd_0768',
    ],
    'ball': [
      'lyd_0072', 'lyd_0649', 'lyd_0650', 'lyd_0772',
      'lyd_0773', 'lyd_0807', 'lyd_0808', 'lyd_0809',
      'lyd_0943',
    ],
    'band': [
      'lyd_0662', 'lyd_0682', 'lyd_0687', 'lyd_0688',
      'lyd_0689', 'lyd_0696', 'lyd_0699', 'lyd_0709',
      'lyd_0723', 'lyd_0724', 'lyd_0725', 'lyd_0726',
      'lyd_0740', 'lyd_0742', 'lyd_0762', 'lyd_0785',
      'lyd_0786', 'lyd_0847', 'lyd_0849', 'lyd_0850',
      'lyd_0851', 'lyd_0852', 'lyd_0853', 'lyd_0854',
      'lyd_0855', 'lyd_0856', 'lyd_0857', 'lyd_0858',
      'lyd_0859', 'lyd_0861', 'lyd_0862', 'lyd_0863',
      'lyd_0889', 'lyd_0926', 'lyd_0932', 'lyd_0992',
    ],
    'band bench': [
      'lyd_0806', 'lyd_0848', 'lyd_0860',
    ],
    'band dip': [
      'lyd_0663',
    ],
    'band pull': [
      'lyd_0690',
    ],
    'battle': [
      'lyd_0896', 'lyd_1042',
    ],
    'bb': [
      'lyd_0062', 'lyd_0095', 'lyd_0142', 'lyd_0143',
      'lyd_0149', 'lyd_0150', 'lyd_0152', 'lyd_0153',
      'lyd_0168', 'lyd_0235', 'lyd_0240', 'lyd_0241',
      'lyd_0242', 'lyd_0284', 'lyd_0324', 'lyd_0325',
      'lyd_0326', 'lyd_0329', 'lyd_0331', 'lyd_0376',
      'lyd_0408', 'lyd_0436', 'lyd_0444', 'lyd_0446',
      'lyd_0548', 'lyd_0549', 'lyd_0550', 'lyd_0552',
      'lyd_0563', 'lyd_0564', 'lyd_0565', 'lyd_0566',
      'lyd_0571', 'lyd_0572', 'lyd_0575', 'lyd_0576',
      'lyd_0578', 'lyd_0579', 'lyd_0581', 'lyd_0582',
      'lyd_0589', 'lyd_0599', 'lyd_0609', 'lyd_0737',
      'lyd_0794', 'lyd_0895',
    ],
    'bb band rack': [
      'lyd_0545',
    ],
    'bb bench': [
      'lyd_0085', 'lyd_0088', 'lyd_0089', 'lyd_0098',
      'lyd_0151', 'lyd_0155', 'lyd_0279', 'lyd_0330',
      'lyd_0577',
    ],
    'bb box': [
      'lyd_0452', 'lyd_0540', 'lyd_0910',
    ],
    'bb landmine': [
      'lyd_0090', 'lyd_0091', 'lyd_0127', 'lyd_0154',
      'lyd_0206', 'lyd_0208', 'lyd_0525', 'lyd_0714',
    ],
    'bb plate': [
      'lyd_0539',
    ],
    'bb preacher': [
      'lyd_0327',
    ],
    'bb rack': [
      'lyd_0170', 'lyd_0176', 'lyd_0239', 'lyd_0251',
      'lyd_0264', 'lyd_0332', 'lyd_0537', 'lyd_0559',
      'lyd_0560', 'lyd_0561', 'lyd_0562', 'lyd_0567',
      'lyd_0568', 'lyd_0569', 'lyd_0570', 'lyd_0573',
      'lyd_0580', 'lyd_0584', 'lyd_0881', 'lyd_0882',
    ],
    'bb rack bench': [
      'lyd_0027', 'lyd_0057', 'lyd_0060', 'lyd_0061',
      'lyd_0063', 'lyd_0232', 'lyd_0266', 'lyd_0328',
      'lyd_0557',
    ],
    'bb rack box': [
      'lyd_0558', 'lyd_0574', 'lyd_0642',
    ],
    'bb rack decline': [
      'lyd_0020',
    ],
    'bb rack incline': [
      'lyd_0011', 'lyd_0052', 'lyd_0272',
    ],
    'belt': [
      'lyd_0606',
    ],
    'bench': [
      'lyd_0001', 'lyd_0009', 'lyd_0012', 'lyd_0014',
      'lyd_0197', 'lyd_0286', 'lyd_0360', 'lyd_0380',
      'lyd_0381', 'lyd_0394', 'lyd_0400', 'lyd_0420',
      'lyd_0428', 'lyd_0433', 'lyd_0441', 'lyd_0462',
      'lyd_0614', 'lyd_0743', 'lyd_0823', 'lyd_0976',
    ],
    'bench box': [
      'lyd_0628',
    ],
    'bicycle': [
      'lyd_1043',
    ],
    'bike': [
      'lyd_1039', 'lyd_1052', 'lyd_1067', 'lyd_1068',
      'lyd_1069', 'lyd_1070', 'lyd_1071',
    ],
    'box': [
      'lyd_0021', 'lyd_0035', 'lyd_0050', 'lyd_0456',
      'lyd_0460', 'lyd_0543', 'lyd_0591', 'lyd_0613',
      'lyd_0616', 'lyd_0625', 'lyd_0627', 'lyd_0637',
      'lyd_0894', 'lyd_0972', 'lyd_1013',
    ],
    'cable': [
      'lyd_0111',
      'lyd_0066', 'lyd_0067', 'lyd_0068', 'lyd_0069',
      'lyd_0070', 'lyd_0071', 'lyd_0082', 'lyd_0107',
      'lyd_0108', 'lyd_0156', 'lyd_0161', 'lyd_0162',
      'lyd_0165', 'lyd_0166', 'lyd_0167', 'lyd_0179',
      'lyd_0184', 'lyd_0189', 'lyd_0200', 'lyd_0223',
      'lyd_0243', 'lyd_0247', 'lyd_0252', 'lyd_0253',
      'lyd_0254', 'lyd_0255', 'lyd_0256', 'lyd_0257',
      'lyd_0258', 'lyd_0259', 'lyd_0260', 'lyd_0261',
      'lyd_0267', 'lyd_0268', 'lyd_0269', 'lyd_0280',
      'lyd_0282', 'lyd_0287', 'lyd_0288', 'lyd_0291',
      'lyd_0334', 'lyd_0342', 'lyd_0343', 'lyd_0345',
      'lyd_0346', 'lyd_0347', 'lyd_0348', 'lyd_0349',
      'lyd_0352', 'lyd_0355', 'lyd_0412', 'lyd_0413',
      'lyd_0414', 'lyd_0415', 'lyd_0416', 'lyd_0417',
      'lyd_0418', 'lyd_0425', 'lyd_0596', 'lyd_0597',
      'lyd_0600', 'lyd_0601', 'lyd_0602', 'lyd_0603',
    ],
    'cable bench': [
      'lyd_0048', 'lyd_0049', 'lyd_0313', 'lyd_0314',
      'lyd_0450',
    ],
    'cable decline': [
      'lyd_0046',
    ],
    'cable incline': [
      'lyd_0013', 'lyd_0130',
    ],
    'cable preacher': [
      'lyd_0344',
    ],
    'calf': [
      'lyd_0164', 'lyd_0595',
    ],
    'captain': [
      'lyd_0365', 'lyd_0366',
    ],
    'climb': [
      'lyd_0695',
    ],
    'climber': [
      'lyd_1038',
    ],
    'crunch': [
      'lyd_0395',
    ],
    'curl': [
      'lyd_0308', 'lyd_0312',
    ],
    'db': [
      'lyd_0030', 'lyd_0031', 'lyd_0039', 'lyd_0041',
      'lyd_0092', 'lyd_0093', 'lyd_0119', 'lyd_0120',
      'lyd_0121', 'lyd_0187', 'lyd_0188', 'lyd_0190',
      'lyd_0191', 'lyd_0192', 'lyd_0193', 'lyd_0198',
      'lyd_0201', 'lyd_0202', 'lyd_0203', 'lyd_0207',
      'lyd_0210', 'lyd_0212', 'lyd_0213', 'lyd_0214',
      'lyd_0215', 'lyd_0216', 'lyd_0217', 'lyd_0218',
      'lyd_0222', 'lyd_0236', 'lyd_0244', 'lyd_0245',
      'lyd_0246', 'lyd_0248', 'lyd_0249', 'lyd_0250',
      'lyd_0274', 'lyd_0275', 'lyd_0276', 'lyd_0281',
      'lyd_0283', 'lyd_0290', 'lyd_0292', 'lyd_0295',
      'lyd_0297', 'lyd_0299', 'lyd_0300', 'lyd_0304',
      'lyd_0338', 'lyd_0340', 'lyd_0341', 'lyd_0353',
      'lyd_0354', 'lyd_0388', 'lyd_0389', 'lyd_0390',
      'lyd_0392', 'lyd_0393', 'lyd_0424',
      'lyd_0430', 'lyd_0431', 'lyd_0432', 'lyd_0434',
      'lyd_0435', 'lyd_0458', 'lyd_0466', 'lyd_0467',
      'lyd_0468', 'lyd_0485', 'lyd_0486', 'lyd_0488',
      'lyd_0489', 'lyd_0490', 'lyd_0491', 'lyd_0492',
      'lyd_0493', 'lyd_0494', 'lyd_0496', 'lyd_0497',
      'lyd_0498', 'lyd_0499', 'lyd_0502', 'lyd_0503',
      'lyd_0504', 'lyd_0505', 'lyd_0507', 'lyd_0508',
      'lyd_0509', 'lyd_0511', 'lyd_0512', 'lyd_0513',
      'lyd_0514', 'lyd_0526', 'lyd_0594', 'lyd_0822',
      'lyd_0902', 'lyd_0923',
    ],
    'db bench': [
      'lyd_0033', 'lyd_0034', 'lyd_0038', 'lyd_0040',
      'lyd_0042', 'lyd_0084', 'lyd_0087', 'lyd_0105',
      'lyd_0106', 'lyd_0131', 'lyd_0227', 'lyd_0228',
      'lyd_0229', 'lyd_0230', 'lyd_0263', 'lyd_0277',
      'lyd_0296', 'lyd_0298', 'lyd_0302', 'lyd_0303',
      'lyd_0306', 'lyd_0309', 'lyd_0310', 'lyd_0311',
      'lyd_0333', 'lyd_0449', 'lyd_0459', 'lyd_0487',
      'lyd_0495', 'lyd_0506', 'lyd_0510', 'lyd_0535',
      'lyd_0604', 'lyd_0605',
    ],
    'db bench box': [
      'lyd_0528',
    ],
    'db box': [
      'lyd_0453', 'lyd_0457', 'lyd_0500', 'lyd_0501',
      'lyd_0538', 'lyd_0984',
    ],
    'db decline': [
      'lyd_0016', 'lyd_0017', 'lyd_0273', 'lyd_0363',
    ],
    'db dip': [
      'lyd_0423',
    ],
    'db incline': [
      'lyd_0005', 'lyd_0006', 'lyd_0007', 'lyd_0051',
      'lyd_0083', 'lyd_0109', 'lyd_0172', 'lyd_0175',
      'lyd_0185', 'lyd_0186', 'lyd_0194', 'lyd_0195',
      'lyd_0196', 'lyd_0262', 'lyd_0270', 'lyd_0271',
      'lyd_0339', 'lyd_0350',
    ],
    'db plate': [
      'lyd_0536',
    ],
    'db preacher': [
      'lyd_0289', 'lyd_0301', 'lyd_0305',
    ],
    'db roman': [
      'lyd_0078',
    ],
    'db sissy': [
      'lyd_0522',
    ],
    'decline': [
      'lyd_0361', 'lyd_0362', 'lyd_0391', 'lyd_0375',
    ],
    'dip': [
      'lyd_0036', 'lyd_0336', 'lyd_0384', 'lyd_0385',
      'lyd_0750',
    ],
    'dip weight plate': [
      'lyd_0075',
    ],
    'dips': [
      'lyd_0047',
    ],
    'donkey': [
      'lyd_0521',
    ],
    'elliptical': [
      'lyd_1045',
    ],
    'extension': [
      'lyd_0307',
    ],
    'ez': [
      'lyd_0059', 'lyd_0144', 'lyd_0145', 'lyd_0148',
      'lyd_0237', 'lyd_0238', 'lyd_0315', 'lyd_0317',
      'lyd_0320', 'lyd_0321', 'lyd_0323', 'lyd_0556',
    ],
    'ez bench': [
      'lyd_0058', 'lyd_0146', 'lyd_0147', 'lyd_0278',
      'lyd_0319',
    ],
    'ez decline': [
      'lyd_0019',
    ],
    'ez incline': [
      'lyd_0010', 'lyd_0322',
    ],
    'ez preacher': [
      'lyd_0316', 'lyd_0318',
    ],
    'fly': [
      'lyd_0074',
    ],
    'ghd': [
      'lyd_0611',
    ],
    'hack': [
      'lyd_0472', 'lyd_0484', 'lyd_0515',
    ],
    'hammer tire': [
      'lyd_0781',
    ],
    'highrow': [
      'lyd_0101', 'lyd_0104',
    ],
    'hinge': [
      'lyd_0517',
    ],
    'hip': [
      'lyd_0518', 'lyd_0519',
    ],
    'hurdle': [
      'lyd_0805',
    ],
    'kb': [
      'lyd_0652', 'lyd_0653', 'lyd_0655', 'lyd_0660',
      'lyd_0661', 'lyd_0672', 'lyd_0674', 'lyd_0681',
      'lyd_0683', 'lyd_0684', 'lyd_0686', 'lyd_0704',
      'lyd_0705', 'lyd_0706', 'lyd_0707', 'lyd_0708',
      'lyd_0710', 'lyd_0711', 'lyd_0712', 'lyd_0716',
      'lyd_0717', 'lyd_0718', 'lyd_0719', 'lyd_0720',
      'lyd_0721', 'lyd_0722', 'lyd_0738', 'lyd_0739',
      'lyd_0745', 'lyd_0746', 'lyd_0749', 'lyd_0752',
      'lyd_0753', 'lyd_0754', 'lyd_0755', 'lyd_0756',
      'lyd_0758', 'lyd_0760', 'lyd_0761',
      'lyd_0777', 'lyd_0778', 'lyd_0779', 'lyd_0780',
      'lyd_0802', 'lyd_0803', 'lyd_0813', 'lyd_0814',
      'lyd_0815', 'lyd_0816', 'lyd_0817', 'lyd_0818',
      'lyd_0819', 'lyd_0820', 'lyd_0821', 'lyd_0828',
      'lyd_0829', 'lyd_0830', 'lyd_0831', 'lyd_0832',
      'lyd_0834', 'lyd_0835', 'lyd_0836', 'lyd_0837',
      'lyd_0838', 'lyd_0839', 'lyd_0841', 'lyd_0842',
      'lyd_0843', 'lyd_0844', 'lyd_0845', 'lyd_0846',
      'lyd_0925',
    ],
    'kb bench': [
      'lyd_0659', 'lyd_0675', 'lyd_0685', 'lyd_0715',
      'lyd_0751', 'lyd_0757', 'lyd_0759', 'lyd_0826',
      'lyd_0827', 'lyd_0840', 'lyd_0878',
    ],
    'kb box': [
      'lyd_0824', 'lyd_0833', 'lyd_0905', 'lyd_0988',
    ],
    'kb incline': [
      'lyd_0648', 'lyd_0698',
    ],
    'kickback': [
      'lyd_0636',
    ],
    'kneelcurl': [
      'lyd_0520',
    ],
    'ladder': [
      'lyd_1054',
    ],
    'lateral': [
      'lyd_0204', 'lyd_0219', 'lyd_0220',
    ],
    'legpress': [
      'lyd_0429', 'lyd_0443', 'lyd_0542', 'lyd_0592',
      'lyd_0607', 'lyd_0644',
    ],
    'lowerpress': [
      'lyd_0018',
    ],
    'lowrow': [
      'lyd_0128', 'lyd_0129', 'lyd_0133',
    ],
    'lyingcurl': [
      'lyd_0440', 'lyd_0442',
    ],
    'lyingpress': [
      'lyd_0043',
    ],
    'massage': [
      'lyd_1016',
    ],
    'med': [
      'lyd_0670', 'lyd_0671', 'lyd_0797', 'lyd_0798',
      'lyd_0825',
    ],
    'nordic': [
      'lyd_0454',
    ],
    'pendulum': [
      'lyd_0516',
      'lyd_0639',
    ],
    'plate': [
      'lyd_0668', 'lyd_0736', 'lyd_0744', 'lyd_0799',
      'lyd_0883',
    ],
    'plate bench': [
      'lyd_0694',
    ],
    'plate bench towel': [
      'lyd_0702',
    ],
    'pool': [
      'lyd_1031', 'lyd_1046', 'lyd_1047', 'lyd_1048',
      'lyd_1055', 'lyd_1057', 'lyd_1058',
    ],
    'press': [
      'lyd_0029', 'lyd_0044',
    ],
    'pull': [
      'lyd_0065', 'lyd_0080', 'lyd_0096', 'lyd_0102',
      'lyd_0113', 'lyd_0115', 'lyd_0118', 'lyd_0134',
      'lyd_0136', 'lyd_0138', 'lyd_0140', 'lyd_0141',
      'lyd_0157', 'lyd_0158', 'lyd_0159', 'lyd_0169',
      'lyd_0180', 'lyd_0335', 'lyd_0403', 'lyd_0404',
      'lyd_0405', 'lyd_0406', 'lyd_0407', 'lyd_0787',
    ],
    'pulldown': [
      'lyd_0112',
      'lyd_0100', 'lyd_0110', 'lyd_0116', 'lyd_0135',
      'lyd_0137', 'lyd_0160', 'lyd_0181', 'lyd_0182',
      'lyd_0183',
    ],
    'pullover': [
      'lyd_0124',
    ],
    'quad': [
      'lyd_0461', 'lyd_0553', 'lyd_0608',
    ],
    'rack': [
      'lyd_0003', 'lyd_0114',
    ],
    'reverse': [
      'lyd_0209',
    ],
    'rings': [
      'lyd_0656', 'lyd_0657', 'lyd_0658', 'lyd_0678',
      'lyd_0679', 'lyd_0680', 'lyd_0713', 'lyd_0775',
      'lyd_0776',
    ],
    'roller': [
      'lyd_0900', 'lyd_0911', 'lyd_0912', 'lyd_1007',
      'lyd_1008', 'lyd_1009', 'lyd_1010', 'lyd_1011',
      'lyd_1012',
    ],
    'roman': [
      'lyd_0079', 'lyd_0139', 'lyd_0356', 'lyd_0455',
      'lyd_0673',
    ],
    'rope': [
      'lyd_1036', 'lyd_1063',
    ],
    'row': [
      'lyd_0099', 'lyd_0103', 'lyd_0122', 'lyd_0123',
      'lyd_0173',
    ],
    'rower': [
      'lyd_1033', 'lyd_1034', 'lyd_1035',
    ],
    'safety rack': [
      'lyd_0541',
    ],
    'sand': [
      'lyd_0885',
    ],
    'seatcalf': [
      'lyd_0529', 'lyd_0530',
    ],
    'seatedcurl': [
      'lyd_0534',
    ],
    'seatedpress': [
      'lyd_0527', 'lyd_0533', 'lyd_0583',
    ],
    'shoulder': [
      'lyd_0205', 'lyd_0221', 'lyd_0231',
    ],
    'shrug': [
      'lyd_0125',
    ],
    'sissy': [
      'lyd_0633',
    ],
    'ski': [
      'lyd_1049',
    ],
    'sled': [
      'lyd_0693', 'lyd_0701', 'lyd_0879',
    ],
    'slide': [
      'lyd_0795', 'lyd_0888', 'lyd_0893',
    ],
    'smith': [
      'lyd_0094', 'lyd_0117', 'lyd_0163', 'lyd_0211',
      'lyd_0475', 'lyd_0476', 'lyd_0477', 'lyd_0479',
      'lyd_0480', 'lyd_0481', 'lyd_0482',
    ],
    'smith bench': [
      'lyd_0037', 'lyd_0224', 'lyd_0225', 'lyd_0294',
      'lyd_0474', 'lyd_0483',
    ],
    'smith box': [
      'lyd_0478',
    ],
    'smith decline': [
      'lyd_0015',
    ],
    'smith incline': [
      'lyd_0004', 'lyd_0171', 'lyd_0226',
    ],
    'stairs': [
      'lyd_1051',
    ],
    'stick': [
      'lyd_0933',
    ],
    'tbar': [
      'lyd_0081', 'lyd_0174',
    ],
    'tire': [
      'lyd_0890',
    ],
    'towel': [
      'lyd_0700', 'lyd_0766', 'lyd_0884',
    ],
    'towel pull': [
      'lyd_0765',
    ],
    'trap': [
      'lyd_0097', 'lyd_0285', 'lyd_0447',
    ],
    'treadmill': [
      'lyd_1061', 'lyd_1062',
    ],
    'trx': [
      'lyd_0651', 'lyd_0654', 'lyd_0664', 'lyd_0665',
      'lyd_0666', 'lyd_0667', 'lyd_0669', 'lyd_0676',
      'lyd_0677', 'lyd_0691', 'lyd_0692', 'lyd_0727',
      'lyd_0728', 'lyd_0729', 'lyd_0730', 'lyd_0731',
      'lyd_0732', 'lyd_0733', 'lyd_0734', 'lyd_0741',
      'lyd_0747', 'lyd_0763', 'lyd_0764', 'lyd_0767',
      'lyd_0769', 'lyd_0788', 'lyd_0789', 'lyd_0790',
      'lyd_0791', 'lyd_0792', 'lyd_0793', 'lyd_0800',
      'lyd_0864', 'lyd_0865', 'lyd_0866', 'lyd_0867',
      'lyd_0868', 'lyd_0869', 'lyd_0870', 'lyd_0871',
      'lyd_0872', 'lyd_0873', 'lyd_0874', 'lyd_0875',
      'lyd_0876', 'lyd_0877', 'lyd_0897', 'lyd_0946',
      'lyd_0980', 'lyd_0994', 'lyd_0995',
    ],
    'twist': [
      'lyd_0396',
    ],
    'upperpress': [
      'lyd_0002', 'lyd_0008',
    ],
    'wallbars': [
      'lyd_0367',
    ],
    'weight pull plate': [
      'lyd_0177',
    ],
    'wheel': [
      'lyd_0379',
    ],
    'wrist plate': [
      'lyd_0748',
    ],
  }
};
