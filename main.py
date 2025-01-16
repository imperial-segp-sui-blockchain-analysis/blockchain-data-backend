import argparse
from argparse import ArgumentParser, Namespace
from datetime import datetime
from src.report_builder import ReportGen
from src.transaction_history import TxHistory, json_to_history


def main() -> None:
    # Set up a command line parser
    parser: ArgumentParser = argparse.ArgumentParser(description="Requsest a report")
    parser.add_argument("startdate", type=str, help="Start date in format YYYY-MM-DD")
    parser.add_argument("enddate", type=str, help="End date in format YYYY-MM-DD")

    args: Namespace = parser.parse_args()

    # Standardise time components
    start_date: datetime = datetime.strptime(args.startdate, "%Y-%m-%d")
    end_date: datetime = datetime.strptime(args.enddate, "%Y-%m-%d")
    print(f"Dates {start_date} to {end_date}")
    # TODO: Connect to an injestor that polls the data from start/end datess
    data: str = """
    [
        {
            "timestamp": 1736976402966, 
            "objects": [
                "08aa68cf0d865924df66611635885686f420bde78d8eb8a9741bc97ff0c715ff", 
                "5c44ceb4c4e8ebb76813c729f8681a449ed1831129ac6e1cf966c7fcefe7dddb", 
                "63abe25d882c9b9f5e2cc410e692912b38c1730db43e2817d5097fd7a6f1aa73", 
                "6ea46d77907acd7a9e2da4f2c0c6863f390001c87f200d3fd862a5df54097628", 
                "b2527f4206377ada228b4f7d936a26dfbf5330e66617bf043e555212b4334e5b", 
                "c0f471030ea348748ab8e861cecbe87c4a977ec2dcd96fe68a8c91e67781f008", 
                "c253150d9b85dadfde8ec267628cc8632bcdaa5dfe44daffa3cc02a3be6f5269", 
                "d66adbdc2ec3b00066888ebf5c99d11e46ff6ce786d227acca8b0cb7bd477bab", 
                "e05dafb5133bcffb8d59f4e12465dc0e9faeaa05e3e342a08fe135800e3e4407"
            ]
        },
        {
            "timestamp": 1736976402966, 
            "objects": [
                "03e77695ff24259707faf4ae061a6284f9a83351a0bce7fdb59bc628ba3f1de3", 
                "114fdbc4e185aa2b151af7427436cb5bbd18fa318cdcc6e159ed077e5dff1ca1", 
                "47dcbbc8561fe3d52198336855f0983878152a12524749e054357ac2e3573d58", 
                "548774808ab28e348eb240383e0a4584b6a604f42dc0ba74fc25c83809a9d767", 
                "5c44ceb4c4e8ebb76813c729f8681a449ed1831129ac6e1cf966c7fcefe7dddb", 
                "985b2568659712decf5fde0bcda0094955ef11cd73e29276a05436e5e9d37a6a", 
                "d3293e25eec41adcb33c2327125af0b74beeef03506a97a2bb28fd34592c3b26", 
                "e05dafb5133bcffb8d59f4e12465dc0e9faeaa05e3e342a08fe135800e3e4407"
            ]
        },
        {
            "timestamp": 1736976402966, 
            "objects": [
                "2426d724007a67c7e896c685f8c040e398a1dad49373a7aa5da7092f01b01582", 
                "6c3def8fc81b655246f026a0836d481bcc383186df6e7d710716d01be99a8cb3", 
                "7404704547b4fca6ef2ea15de83f8f8b787b2dee04ec3572e2e17fca42a5abf0", 
                "d335e8aa19d6dc04273d77e364c936bad69db4905a4ab3b2733d644dd2b31e0a", 
                "e2d83da90575a47ccb7e829804896e28107b519c356e6872fd3f36ea6ae32418", 
                "e9b614e548f9b5522ebbe8c6623da8b3edd3ba5c0752dac4ed38eb72dfee9c6d", 
                "f948981b806057580f91622417534f491da5f61aeaf33d0ed8e69fd5691c95ce"
            ]
        }
    ]
    """

    history: TxHistory = json_to_history(data)

    # Run a report based on desired metrics
    report = ReportGen(history)
    report.analyse_objs_per_transaction()
    report.analyse_object_popularity()
    report.save()


if __name__ == "__main__":
    main()
