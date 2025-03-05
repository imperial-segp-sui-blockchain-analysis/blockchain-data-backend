from typing import Any, Generic, List, Optional, TypeVar
from collections import deque

from src.progress.progress_loader import ProgressLoader
from src.pipeline.stage import IdentityStage, Source, Stage
from src.pipeline.consumer import Consumer

T = TypeVar("T")  # input data type
S = TypeVar("S")  # output data type
StageType = TypeVar("StageType", bound=Stage[Any, Any])


class Pipeline(Generic[T, S]):

    def __init__(
        self,
        source: Source[T],
        # TODO: make type checking more strict between stages
        stages: List[StageType],
        out_consumer: Consumer[S],
        progress_loader: Optional[ProgressLoader] = None,
        capacity: Optional[int] = None,
    ) -> None:
        self.source = source

        self.stages = stages
        self.out_consumer = out_consumer
        self.capacity = capacity or len(self.stages)
        self.progress_loader = progress_loader

    def run(self) -> None:
        stages: List[Any] = self.stages

        # if no stages provided, add an identity stage and assume we are consuming from the input stream
        if len(self.stages) == 0:
            stages = [IdentityStage[Any]()]

        self.out_consumer.set_capacity(self.capacity)
        curr = self.source.get_input_stream()

        for stage in stages:
            curr = stage.process(curr, self.out_consumer)

        # Needed so that the data goes through because it is lazy
        deque(curr, maxlen=0)
        self.out_consumer.close()
